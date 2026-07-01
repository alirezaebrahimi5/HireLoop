"use client";

import { useCallback, useEffect, useRef, useState } from "react";

type SpeechRecognitionCtor = new () => SpeechRecognition;

function getRecognitionCtor(): SpeechRecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as Window & {
    SpeechRecognition?: SpeechRecognitionCtor;
    webkitSpeechRecognition?: SpeechRecognitionCtor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

type Options = {
  /** When false, mic stops entirely. */
  enabled?: boolean;
  /** Pause while Jordan is speaking or an answer is sending. */
  paused?: boolean;
  onPartial?: (text: string) => void;
  /** Called after ~1.2s of silence with the full utterance. */
  onUtterance: (text: string) => void;
  lang?: string;
  silenceMs?: number;
};

/**
 * Continuous speech-to-text — speak naturally; utterances auto-submit to the chat.
 *
 * Callbacks and live config are held in refs so `start`/`stop` keep stable
 * identities. Without this, inline callbacks would re-create the recognizer on
 * every render and the mic would never capture a stable session.
 */
export function useConversationSpeech({
  enabled = true,
  paused = false,
  onPartial,
  onUtterance,
  lang = "en-US",
  silenceMs = 1200,
}: Options) {
  const [listening, setListening] = useState(false);
  const [supported, setSupported] = useState(false);
  const [denied, setDenied] = useState(false);

  const recRef = useRef<SpeechRecognition | null>(null);
  const bufferRef = useRef("");
  const silenceTimer = useRef<number | null>(null);
  const activeRef = useRef(false);

  // Live values kept in refs so the recognizer never needs re-creating.
  const cbRef = useRef({ onPartial, onUtterance });
  cbRef.current = { onPartial, onUtterance };
  const enabledRef = useRef(enabled);
  const pausedRef = useRef(paused);
  const langRef = useRef(lang);
  langRef.current = lang;
  const silenceRef = useRef(silenceMs);
  silenceRef.current = silenceMs;

  useEffect(() => {
    setSupported(getRecognitionCtor() !== null);
  }, []);

  const clearSilenceTimer = useCallback(() => {
    if (silenceTimer.current) {
      window.clearTimeout(silenceTimer.current);
      silenceTimer.current = null;
    }
  }, []);

  const flushUtterance = useCallback(() => {
    clearSilenceTimer();
    const text = bufferRef.current.trim();
    bufferRef.current = "";
    cbRef.current.onPartial?.("");
    if (text) cbRef.current.onUtterance(text);
  }, [clearSilenceTimer]);

  const stop = useCallback(() => {
    activeRef.current = false;
    clearSilenceTimer();
    const rec = recRef.current;
    recRef.current = null;
    if (rec) {
      rec.onresult = null;
      rec.onend = null;
      rec.onerror = null;
      try {
        rec.stop();
      } catch {
        /* already stopped */
      }
    }
    setListening(false);
  }, [clearSilenceTimer]);

  const start = useCallback(() => {
    const Ctor = getRecognitionCtor();
    if (!Ctor || activeRef.current) return false;

    activeRef.current = true;
    bufferRef.current = "";

    const rec = new Ctor();
    rec.lang = langRef.current;
    rec.continuous = true;
    rec.interimResults = true;
    rec.maxAlternatives = 1;

    const scheduleFlush = () => {
      clearSilenceTimer();
      silenceTimer.current = window.setTimeout(flushUtterance, silenceRef.current);
    };

    rec.onresult = (event: SpeechRecognitionEvent) => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const chunk = event.results[i][0]?.transcript ?? "";
        if (event.results[i].isFinal) {
          bufferRef.current = `${bufferRef.current} ${chunk}`.trim();
          scheduleFlush();
        } else {
          interim += chunk;
        }
      }
      const preview = `${bufferRef.current} ${interim}`.trim();
      cbRef.current.onPartial?.(preview);
    };

    rec.onerror = (event: Event) => {
      const err = (event as Event & { error?: string }).error;
      if (err === "not-allowed" || err === "service-not-allowed") {
        setDenied(true);
        activeRef.current = false;
        setListening(false);
      }
      // Other errors (no-speech, aborted, network) fall through to onend, which
      // restarts the recognizer when still active.
    };

    rec.onend = () => {
      setListening(false);
      if (activeRef.current && enabledRef.current && !pausedRef.current) {
        window.setTimeout(() => {
          if (activeRef.current && enabledRef.current && !pausedRef.current) {
            try {
              rec.start();
              setListening(true);
            } catch {
              activeRef.current = false;
            }
          }
        }, 300);
      } else {
        activeRef.current = false;
      }
    };

    recRef.current = rec;
    try {
      rec.start();
      setListening(true);
      return true;
    } catch {
      activeRef.current = false;
      return false;
    }
  }, [clearSilenceTimer, flushUtterance]);

  // Single control effect — only re-runs when enabled/paused/supported change.
  useEffect(() => {
    enabledRef.current = enabled;
    pausedRef.current = paused;

    if (!supported || !enabled || denied) {
      stop();
      return;
    }
    if (paused) {
      flushUtterance();
      stop();
      return;
    }
    if (!activeRef.current) start();
  }, [enabled, paused, supported, denied, start, stop, flushUtterance]);

  useEffect(() => () => stop(), [stop]);

  return { supported, listening, denied, start, stop, flushUtterance };
}

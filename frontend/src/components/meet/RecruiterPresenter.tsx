"use client";

import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from "react";
import { api } from "@/lib/api";
import type { RecruiterConfig } from "@/lib/types";
import { DidRecruiterVideo, type DidRecruiterHandle } from "@/components/meet/DidRecruiterVideo";
import {
  LipsyncRecruiterVideo,
  type LipsyncRecruiterHandle,
} from "@/components/meet/LipsyncRecruiterVideo";
import { PhotoRecruiterAvatar } from "@/components/meet/PhotoRecruiterAvatar";

export const RECRUITER_NAME = "Jordan";
const LOCAL_PORTRAIT = "/recruiter/jordan.jpg";

export type RecruiterPresenterHandle = {
  speak: (text: string) => Promise<void>;
  cancel: () => void;
  ready: boolean;
};

type Props = {
  className?: string;
  variant?: "main" | "pip";
  onSpeakingChange?: (speaking: boolean) => void;
  onReady?: (mode: RecruiterConfig["mode"]) => void;
};

export const RecruiterPresenter = forwardRef<RecruiterPresenterHandle, Props>(
  function RecruiterPresenter(
    { className = "", variant = "main", onSpeakingChange, onReady },
    ref,
  ) {
    const [config, setConfig] = useState<RecruiterConfig | null>(null);
    const [speaking, setSpeaking] = useState(false);
    const [audioLevel, setAudioLevel] = useState(0);
    const [didFailed, setDidFailed] = useState(false);
    const [portraitUrl, setPortraitUrl] = useState(LOCAL_PORTRAIT);
    const didRef = useRef<DidRecruiterHandle>(null);
    const lipsyncRef = useRef<LipsyncRecruiterHandle>(null);
    const audioRef = useRef<HTMLAudioElement | null>(null);
    const analyserRaf = useRef<number | null>(null);
    const pendingSpeakRef = useRef<string[]>([]);
    const speakImplRef = useRef<(text: string) => Promise<void>>(async () => {});

    useEffect(() => {
      api
        .recruiterConfig()
        .then((c) => {
          setConfig(c);
          setPortraitUrl(c.portrait_url || LOCAL_PORTRAIT);
          onReady?.(c.mode);
        })
        .catch(() => {
          setConfig({
            name: RECRUITER_NAME,
            mode: "browser",
            portrait_url: LOCAL_PORTRAIT,
            tts_available: false,
            did: null,
          });
          onReady?.("browser");
        });
    }, [onReady]);

    useEffect(() => {
      onSpeakingChange?.(speaking);
    }, [speaking, onSpeakingChange]);

    const stopAudio = useCallback(() => {
      if (analyserRaf.current) {
        cancelAnimationFrame(analyserRaf.current);
        analyserRaf.current = null;
      }
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current.src = "";
        audioRef.current = null;
      }
      if (typeof window !== "undefined" && window.speechSynthesis) {
        window.speechSynthesis.cancel();
      }
      didRef.current?.interrupt();
      lipsyncRef.current?.cancel();
      setSpeaking(false);
      setAudioLevel(0);
    }, []);

    const speakBrowser = useCallback((text: string) => {
      return new Promise<void>((resolve) => {
        if (typeof window === "undefined" || !window.speechSynthesis) {
          resolve();
          return;
        }
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text);
        u.rate = 0.95;
        u.onstart = () => setSpeaking(true);
        u.onend = () => {
          setSpeaking(false);
          resolve();
        };
        u.onerror = () => {
          setSpeaking(false);
          resolve();
        };
        window.speechSynthesis.speak(u);
      });
    }, []);

    // Natural Gemini voice played over the portrait (used only if a lip-sync
    // video can't be produced — it is NOT the robotic browser voice).
    const speakNeural = useCallback(async (text: string) => {
      const blob = await api.recruiterSpeak(text);
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audioRef.current = audio;

      let ctx: AudioContext | null = null;
      try {
        ctx = new AudioContext();
        const source = ctx.createMediaElementSource(audio);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 256;
        source.connect(analyser);
        analyser.connect(ctx.destination);
        const data = new Uint8Array(analyser.frequencyBinCount);
        const tick = () => {
          analyser.getByteFrequencyData(data);
          const avg = data.reduce((a, b) => a + b, 0) / data.length / 255;
          setAudioLevel(avg);
          analyserRaf.current = requestAnimationFrame(tick);
        };
        tick();
      } catch {
        // optional analyser
      }

      setSpeaking(true);
      await new Promise<void>((resolve, reject) => {
        audio.onended = () => resolve();
        audio.onerror = () => reject(new Error("Audio playback failed"));
        void audio.play().catch(reject);
      }).finally(() => {
        URL.revokeObjectURL(url);
        if (analyserRaf.current) cancelAnimationFrame(analyserRaf.current);
        if (ctx) void ctx.close();
        setAudioLevel(0);
        setSpeaking(false);
        audioRef.current = null;
      });
    }, []);

    const runSpeak = useCallback(
      async (text: string) => {
        const trimmed = text.trim();
        if (!trimmed) return;
        stopAudio();

        // Lip-sync mode: every line is a D-ID video. The voice is baked into the
        // video, so it is always the natural Gemini voice — it can never fall back
        // to the robotic browser voice. If the video can't be made (network/credits),
        // we retry once, then play the natural Gemini audio over the portrait.
        if (config?.mode === "lipsync") {
          if (!lipsyncRef.current) {
            pendingSpeakRef.current.push(trimmed);
            return;
          }
          try {
            await lipsyncRef.current.speak(trimmed);
            return;
          } catch {
            try {
              await lipsyncRef.current.speak(trimmed);
              return;
            } catch {
              // last resort: natural Gemini audio (not robotic)
            }
          }
          if (config.tts_available) {
            try {
              await speakNeural(trimmed);
              return;
            } catch {
              /* nothing else to try */
            }
          }
          return;
        }

        if (config?.mode === "did" && !didFailed && config.did && didRef.current?.connected) {
          setSpeaking(true);
          await didRef.current.speak(trimmed);
          return;
        }

        if (config?.tts_available) {
          try {
            await speakNeural(trimmed);
            return;
          } catch {
            // browser fallback only when no neural voice is available
          }
        }

        await speakBrowser(trimmed);
      },
      [config, didFailed, speakBrowser, speakNeural, stopAudio],
    );

    speakImplRef.current = runSpeak;

    const flushPending = useCallback(async () => {
      while (pendingSpeakRef.current.length) {
        const next = pendingSpeakRef.current.shift();
        if (next) await speakImplRef.current(next);
      }
    }, []);

    useImperativeHandle(ref, () => ({
      ready: config !== null,
      cancel: stopAudio,
      async speak(text: string) {
        const trimmed = text.trim();
        if (!trimmed) return;
        // In lip-sync mode, wait for the video element to mount before playing.
        if (config?.mode === "lipsync" && !lipsyncRef.current) {
          pendingSpeakRef.current.push(trimmed);
          return;
        }
        await runSpeak(trimmed);
      },
    }));

    useEffect(() => {
      if (config?.mode === "lipsync") void flushPending();
    }, [config, flushPending]);

    useEffect(() => () => stopAudio(), [stopAudio]);

    const handleDidError = useCallback(() => {
      setDidFailed(true);
    }, []);

    const useLipsync = config?.mode === "lipsync";
    const useDid = config?.mode === "did" && config.did && !didFailed;

    if (!config) {
      return (
        <div className={`flex items-center justify-center bg-[#111] text-sm text-white/60 ${className}`}>
          Loading recruiter…
        </div>
      );
    }

    if (useLipsync) {
      return (
        <LipsyncRecruiterVideo
          ref={lipsyncRef}
          portraitUrl={portraitUrl}
          fallbackPortrait={LOCAL_PORTRAIT}
          speakVideo={api.recruiterSpeakVideo}
          className={className}
          variant={variant}
          onSpeakingChange={setSpeaking}
          onMounted={() => void flushPending()}
        />
      );
    }

    if (useDid) {
      return (
        <DidRecruiterVideo
          ref={didRef}
          agentId={config.did!.agent_id}
          clientKey={config.did!.client_key}
          className={className}
          variant={variant}
          onSpeakingChange={setSpeaking}
          onError={handleDidError}
          connectTimeoutMs={12000}
        />
      );
    }

    return (
      <PhotoRecruiterAvatar
        portraitUrl={portraitUrl}
        fallbackPortrait={LOCAL_PORTRAIT}
        speaking={speaking}
        audioLevel={audioLevel}
        className={className}
        variant={variant}
      />
    );
  },
);

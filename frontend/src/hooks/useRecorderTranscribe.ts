"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";

/** Decode a recorded blob and re-encode it as a mono 16 kHz WAV. */
async function toWav(blob: Blob): Promise<Blob> {
  const AudioCtx =
    window.AudioContext ??
    (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
  const ctx = new AudioCtx();
  try {
    const buf = await ctx.decodeAudioData(await blob.arrayBuffer());
    const targetRate = 16000;
    const channel = buf.getChannelData(0);
    const ratio = buf.sampleRate / targetRate;
    const outLen = Math.floor(channel.length / ratio);
    const pcm = new Int16Array(outLen);
    for (let i = 0; i < outLen; i++) {
      const sample = channel[Math.floor(i * ratio)] ?? 0;
      const clamped = Math.max(-1, Math.min(1, sample));
      pcm[i] = clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff;
    }
    return encodeWav(pcm, targetRate);
  } finally {
    void ctx.close();
  }
}

function encodeWav(pcm: Int16Array, sampleRate: number): Blob {
  const buffer = new ArrayBuffer(44 + pcm.length * 2);
  const view = new DataView(buffer);
  const writeStr = (offset: number, s: string) => {
    for (let i = 0; i < s.length; i++) view.setUint8(offset + i, s.charCodeAt(i));
  };
  writeStr(0, "RIFF");
  view.setUint32(4, 36 + pcm.length * 2, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, pcm.length * 2, true);
  let offset = 44;
  for (let i = 0; i < pcm.length; i++, offset += 2) view.setInt16(offset, pcm[i], true);
  return new Blob([view], { type: "audio/wav" });
}

type Options = {
  /** Shared mic/camera stream (reused when it has a live audio track). */
  streamRef: React.RefObject<MediaStream | null>;
  onTranscript: (text: string) => void;
  onError?: (message: string) => void;
  /** Hands-free mode: auto-record when speech is detected, auto-send on pause. */
  auto?: boolean;
  /** Pause auto-listening (e.g. while Jordan speaks or an answer is sending). */
  paused?: boolean;
  silenceMs?: number;
};

const SPEECH_RMS = 0.01; // volume above which we treat audio as speech
const MIN_SPEECH_MS = 300; // ignore blips shorter than this

export function useRecorderTranscribe({
  streamRef,
  onTranscript,
  onError,
  auto = false,
  paused = false,
  silenceMs = 1200,
}: Options) {
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [listening, setListening] = useState(false);
  const [supported, setSupported] = useState(false);
  const [level, setLevel] = useState(0);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const ownStreamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const startingRef = useRef(false);

  // Live config for the VAD loop (kept in refs so the loop stays stable).
  const cbRef = useRef({ onTranscript, onError });
  cbRef.current = { onTranscript, onError };
  const autoRef = useRef(auto);
  const pausedRef = useRef(paused);
  const silenceRef = useRef(silenceMs);
  silenceRef.current = silenceMs;

  const vadRaf = useRef<number | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const speakingRef = useRef(false);
  const speechStartRef = useRef(0);
  const silenceStartRef = useRef(0);
  const transcribingRef = useRef(false);

  useEffect(() => {
    setSupported(typeof window !== "undefined" && typeof window.MediaRecorder !== "undefined");
  }, []);

  const resolveStream = useCallback(async (): Promise<MediaStream | null> => {
    // Use a dedicated audio-only stream so the recorder is independent of the
    // camera being off or the call's mute toggle.
    if (ownStreamRef.current?.getAudioTracks().some((t) => t.readyState === "live")) {
      ownStreamRef.current.getAudioTracks().forEach((t) => (t.enabled = true));
      return ownStreamRef.current;
    }
    const shared = streamRef.current;
    const sharedAudio = shared?.getAudioTracks().filter((t) => t.readyState === "live") ?? [];
    if (sharedAudio.length > 0) {
      sharedAudio.forEach((t) => (t.enabled = true));
      return shared;
    }
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      cbRef.current.onError?.("Microphone is not supported in this browser.");
      return null;
    }
    try {
      const s = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      ownStreamRef.current = s;
      return s;
    } catch {
      cbRef.current.onError?.(
        "Couldn't access your microphone. Allow mic permission in your browser and retry.",
      );
      return null;
    }
  }, [streamRef]);

  const beginRecording = useCallback((stream: MediaStream): boolean => {
    if (recorderRef.current) return false;
    const mime = MediaRecorder.isTypeSupported("audio/webm")
      ? "audio/webm"
      : MediaRecorder.isTypeSupported("audio/ogg")
        ? "audio/ogg"
        : "";
    let rec: MediaRecorder;
    try {
      rec = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
    } catch {
      cbRef.current.onError?.("Recording is not supported in this browser.");
      return false;
    }
    chunksRef.current = [];
    rec.ondataavailable = (e) => {
      if (e.data.size > 0) chunksRef.current.push(e.data);
    };
    rec.onstop = async () => {
      recorderRef.current = null;
      setRecording(false);
      const recorded = new Blob(chunksRef.current, { type: rec.mimeType || "audio/webm" });
      chunksRef.current = [];
      if (recorded.size < 1200) return;
      setTranscribing(true);
      try {
        const wav = await toWav(recorded).catch(() => recorded);
        const text = await api.recruiterTranscribe(wav);
        if (text.trim()) cbRef.current.onTranscript(text.trim());
      } catch (e) {
        cbRef.current.onError?.(
          e instanceof ApiError ? e.message : "Could not transcribe your answer. Please try again.",
        );
      } finally {
        setTranscribing(false);
      }
    };
    recorderRef.current = rec;
    rec.start();
    setRecording(true);
    return true;
  }, []);

  const finishRecording = useCallback(() => {
    const rec = recorderRef.current;
    if (rec && rec.state !== "inactive") rec.stop();
  }, []);

  // ---- Manual push-to-talk ----
  const start = useCallback(async () => {
    if (recorderRef.current || startingRef.current) return false;
    startingRef.current = true;
    try {
      const stream = await resolveStream();
      if (!stream || stream.getAudioTracks().length === 0) return false;
      return beginRecording(stream);
    } finally {
      startingRef.current = false;
    }
  }, [resolveStream, beginRecording]);

  const stop = useCallback(() => finishRecording(), [finishRecording]);

  // ---- Hands-free voice-activity detection ----
  useEffect(() => {
    autoRef.current = auto;
    pausedRef.current = paused;
  }, [auto, paused]);

  useEffect(() => {
    if (!auto || !supported) return;
    let cancelled = false;

    const run = async () => {
      const stream = await resolveStream();
      if (!stream || cancelled) {
        setListening(false);
        return;
      }
      const AudioCtx =
        window.AudioContext ??
        (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      const ctx = new AudioCtx();
      audioCtxRef.current = ctx;
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 512;
      source.connect(analyser);
      const data = new Uint8Array(analyser.fftSize);
      setListening(true);

      const tick = () => {
        if (cancelled) return;
        analyser.getByteTimeDomainData(data);
        let sum = 0;
        for (let i = 0; i < data.length; i++) {
          const x = (data[i] - 128) / 128;
          sum += x * x;
        }
        const rms = Math.sqrt(sum / data.length);
        setLevel(rms);
        const now = performance.now();
        const blocked = pausedRef.current || transcribingRef.current;

        if (!blocked && rms > SPEECH_RMS) {
          if (!speakingRef.current) {
            speakingRef.current = true;
            speechStartRef.current = now;
            beginRecording(stream);
          }
          silenceStartRef.current = 0;
        } else if (speakingRef.current) {
          if (!silenceStartRef.current) {
            silenceStartRef.current = now;
          } else if (now - silenceStartRef.current > silenceRef.current) {
            speakingRef.current = false;
            const spoke = now - speechStartRef.current;
            silenceStartRef.current = 0;
            if (spoke > MIN_SPEECH_MS) finishRecording();
            else {
              // Too short — drop it without transcribing.
              const rec = recorderRef.current;
              if (rec && rec.state !== "inactive") {
                chunksRef.current = [];
                rec.stop();
              }
            }
          }
        }
        vadRaf.current = requestAnimationFrame(tick);
      };
      tick();
    };

    void run();

    return () => {
      cancelled = true;
      if (vadRaf.current) cancelAnimationFrame(vadRaf.current);
      vadRaf.current = null;
      speakingRef.current = false;
      silenceStartRef.current = 0;
      const rec = recorderRef.current;
      if (rec && rec.state !== "inactive") rec.stop();
      if (audioCtxRef.current) {
        void audioCtxRef.current.close();
        audioCtxRef.current = null;
      }
      setListening(false);
      setLevel(0);
    };
  }, [auto, supported, resolveStream, beginRecording, finishRecording]);

  // Mirror transcribing into a ref for the VAD loop (declared above).
  transcribingRef.current = transcribing;

  useEffect(
    () => () => {
      const rec = recorderRef.current;
      if (rec && rec.state !== "inactive") rec.stop();
      ownStreamRef.current?.getTracks().forEach((t) => t.stop());
    },
    [],
  );

  return { supported, recording, transcribing, listening, level, start, stop };
}

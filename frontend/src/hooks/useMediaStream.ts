"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { loadMediaPrefs, saveMediaPrefs, type MediaPrefs } from "@/lib/mediaPrefs";

type Options = {
  autoStart?: boolean;
  initial?: MediaPrefs;
};

export function useMediaStream({ autoStart = true, initial }: Options = {}) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const startedRef = useRef(false);

  const [videoEnabled, setVideoEnabled] = useState(() => (initial ?? loadMediaPrefs()).video);
  const [audioEnabled, setAudioEnabled] = useState(() => (initial ?? loadMediaPrefs()).audio);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const stop = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setReady(false);
    startedRef.current = false;
  }, []);

  const start = useCallback(async () => {
    if (startedRef.current) return;
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setError("Camera and microphone are not supported in this browser.");
      return;
    }
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: { echoCancellation: true, noiseSuppression: true },
      });
      stream.getVideoTracks().forEach((t) => {
        t.enabled = videoEnabled;
      });
      stream.getAudioTracks().forEach((t) => {
        t.enabled = audioEnabled;
      });
      streamRef.current = stream;
      startedRef.current = true;
      const el = videoRef.current;
      if (el) {
        el.srcObject = stream;
        await el.play().catch(() => undefined);
      }
      setReady(true);
      saveMediaPrefs({ video: videoEnabled, audio: audioEnabled });
    } catch (e) {
      const msg =
        e instanceof DOMException && e.name === "NotAllowedError"
          ? "Allow camera and microphone access to join the interview."
          : "Could not access camera or microphone.";
      setError(msg);
    }
  }, [audioEnabled, videoEnabled]);

  useEffect(() => {
    if (!autoStart) return;
    void start();
    return () => stop();
    // Mount-only lifecycle for stream capture.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoStart]);

  useEffect(() => {
    if (!streamRef.current) return;
    streamRef.current.getVideoTracks().forEach((t) => {
      t.enabled = videoEnabled;
    });
    streamRef.current.getAudioTracks().forEach((t) => {
      t.enabled = audioEnabled;
    });
    saveMediaPrefs({ video: videoEnabled, audio: audioEnabled });
  }, [videoEnabled, audioEnabled]);

  const toggleVideo = useCallback(() => setVideoEnabled((v) => !v), []);
  const toggleAudio = useCallback(() => setAudioEnabled((v) => !v), []);

  return {
    videoRef,
    streamRef,
    ready,
    error,
    videoEnabled,
    audioEnabled,
    toggleVideo,
    toggleAudio,
    start,
    stop,
  };
}

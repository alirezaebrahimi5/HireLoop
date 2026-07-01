"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export function useScreenShare() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [sharing, setSharing] = useState(false);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // The screen <video> is only mounted once `sharing` is true, so attaching the
  // stream inside start() (before the element exists) leaves it black. Re-attach
  // here, after the element has mounted.
  useEffect(() => {
    const el = videoRef.current;
    if (sharing && el && streamRef.current && el.srcObject !== streamRef.current) {
      el.srcObject = streamRef.current;
      void el.play().catch(() => undefined);
    }
  }, [sharing, ready]);

  const stop = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setSharing(false);
    setReady(false);
  }, []);

  const start = useCallback(async () => {
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getDisplayMedia) {
      setError("Screen sharing is not supported in this browser.");
      return;
    }
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getDisplayMedia({
        video: { displaySurface: "monitor" } as MediaTrackConstraints,
        audio: false,
      });
      const track = stream.getVideoTracks()[0];
      if (track) {
        track.onended = () => stop();
      }
      streamRef.current = stream;
      const el = videoRef.current;
      if (el) {
        el.srcObject = stream;
        await el.play().catch(() => undefined);
      }
      setSharing(true);
      setReady(true);
    } catch (e) {
      if (e instanceof DOMException && e.name === "NotAllowedError") {
        setError("Screen share was cancelled or denied.");
      } else {
        setError("Could not share your screen.");
      }
    }
  }, [stop]);

  const toggle = useCallback(async () => {
    if (sharing) stop();
    else await start();
  }, [sharing, start, stop]);

  return {
    videoRef,
    sharing,
    ready,
    error,
    start,
    stop,
    toggle,
  };
}

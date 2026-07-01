"use client";

import {
  forwardRef,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from "react";
import { RECRUITER_NAME } from "@/components/meet/RecruiterPresenter";

export type DidRecruiterHandle = {
  speak: (text: string) => Promise<void>;
  interrupt: () => void;
  connected: boolean;
};

type Props = {
  agentId: string;
  clientKey: string;
  className?: string;
  variant?: "main" | "pip";
  onSpeakingChange?: (speaking: boolean) => void;
  onConnectionChange?: (connected: boolean) => void;
  onError?: (message: string) => void;
  connectTimeoutMs?: number;
};

/** D-ID Agents SDK — photoreal talking-head recruiter over WebRTC. */
export const DidRecruiterVideo = forwardRef<DidRecruiterHandle, Props>(function DidRecruiterVideo(
  {
    agentId,
    clientKey,
    className = "",
    variant = "main",
    onSpeakingChange,
    onConnectionChange,
    onError,
    connectTimeoutMs = 15000,
  },
  ref,
) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const agentRef = useRef<Awaited<
    ReturnType<typeof import("@d-id/client-sdk").createAgentManager>
  > | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [connected, setConnected] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [idleVideo, setIdleVideo] = useState<string | null>(null);

  useEffect(() => {
    onSpeakingChange?.(speaking);
  }, [speaking, onSpeakingChange]);

  useEffect(() => {
    onConnectionChange?.(connected);
  }, [connected, onConnectionChange]);

  useEffect(() => {
    let cancelled = false;
    let timeoutId: number | undefined;

    async function boot() {
      try {
        const sdk = await import("@d-id/client-sdk");
        const callbacks = {
          onSrcObjectReady(value: MediaStream) {
            streamRef.current = value;
            if (videoRef.current) {
              videoRef.current.srcObject = value;
              void videoRef.current.play().catch(() => {});
            }
            return value;
          },
          onVideoStateChange(state: string) {
            if (state === "STOP") {
              setSpeaking(false);
              if (videoRef.current) {
                videoRef.current.srcObject = null;
                const idle = agentRef.current?.agent?.presenter?.idle_video;
                if (idle) {
                  videoRef.current.src = idle;
                  void videoRef.current.play().catch(() => {});
                }
              }
            } else {
              setSpeaking(true);
              if (videoRef.current) {
                videoRef.current.src = "";
                if (streamRef.current) {
                  videoRef.current.srcObject = streamRef.current;
                  void videoRef.current.play().catch(() => {});
                }
              }
            }
          },
          onConnectionStateChange(state: string) {
            const isConnected = state === "connected";
            setConnected(isConnected);
          },
          onError(error: Error) {
            onError?.(error.message || "D-ID avatar error");
          },
        };

        const manager = await sdk.createAgentManager(agentId, {
          auth: { type: "key", clientKey },
          callbacks,
          streamOptions: { compatibilityMode: "auto", streamWarmup: true, fluent: true },
        });

        if (cancelled) {
          manager.disconnect();
          return;
        }

        agentRef.current = manager;
        setIdleVideo(manager.agent?.presenter?.idle_video ?? null);

        timeoutId = window.setTimeout(() => {
          if (!cancelled) {
            onError?.("D-ID connection timed out");
          }
        }, connectTimeoutMs);

        await manager.connect();
        if (timeoutId) window.clearTimeout(timeoutId);
      } catch (e) {
        if (timeoutId) window.clearTimeout(timeoutId);
        if (!cancelled) {
          onError?.(e instanceof Error ? e.message : "Could not start D-ID recruiter");
        }
      }
    }

    void boot();

    return () => {
      cancelled = true;
      if (timeoutId) window.clearTimeout(timeoutId);
      agentRef.current?.disconnect();
      agentRef.current = null;
    };
  }, [agentId, clientKey, connectTimeoutMs, onError]);

  useImperativeHandle(ref, () => ({
    connected,
    interrupt() {
      agentRef.current?.interrupt({ type: "manual" });
      setSpeaking(false);
    },
    async speak(text: string) {
      const trimmed = text.trim();
      if (!trimmed || !agentRef.current) return;
      setSpeaking(true);
      await agentRef.current.speak({ type: "text", input: trimmed });
    },
  }));

  const isPip = variant === "pip";

  return (
    <div className={`relative overflow-hidden bg-black ${className}`}>
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted={false}
        poster={idleVideo ?? undefined}
        className={`h-full w-full object-cover ${isPip ? "object-top" : "object-[center_20%]"}`}
      />
      <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/75 to-transparent px-3 py-2">
        <p className={`font-medium text-white ${isPip ? "text-xs" : "text-sm"}`}>{RECRUITER_NAME}</p>
        <p className="text-[10px] text-white/70">
          {!connected ? "Connecting…" : speaking ? "Speaking…" : "Your AI recruiter"}
        </p>
      </div>
    </div>
  );
});

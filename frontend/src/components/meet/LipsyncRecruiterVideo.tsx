"use client";

import {
  forwardRef,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from "react";
import { RECRUITER_NAME } from "@/components/meet/RecruiterPresenter";

export type LipsyncRecruiterHandle = {
  speak: (text: string) => Promise<void>;
  cancel: () => void;
};

type Props = {
  portraitUrl: string;
  fallbackPortrait?: string;
  className?: string;
  variant?: "main" | "pip";
  speakVideo: (text: string) => Promise<Blob>;
  onSpeakingChange?: (speaking: boolean) => void;
  onMounted?: () => void;
};

/** Lip-synced recruiter — D-ID video synced to Gemini TTS audio. */
export const LipsyncRecruiterVideo = forwardRef<LipsyncRecruiterHandle, Props>(
  function LipsyncRecruiterVideo(
    {
      portraitUrl,
      fallbackPortrait = "/recruiter/jordan.jpg",
      className = "",
      variant = "main",
      speakVideo,
      onSpeakingChange,
      onMounted,
    },
    ref,
  ) {
    const videoRef = useRef<HTMLVideoElement>(null);
    const objectUrlRef = useRef<string | null>(null);
    const [preparing, setPreparing] = useState(false);
    const [speaking, setSpeaking] = useState(false);
    const [poster, setPoster] = useState(portraitUrl);

    useEffect(() => {
      setPoster(portraitUrl);
    }, [portraitUrl]);

    useEffect(() => {
      onMounted?.();
    }, [onMounted]);

    useEffect(() => {
      onSpeakingChange?.(speaking || preparing);
    }, [speaking, preparing, onSpeakingChange]);

    useEffect(
      () => () => {
        if (objectUrlRef.current) URL.revokeObjectURL(objectUrlRef.current);
      },
      [],
    );

    useImperativeHandle(ref, () => ({
      cancel() {
        videoRef.current?.pause();
        if (videoRef.current) videoRef.current.src = "";
        setSpeaking(false);
        setPreparing(false);
      },
      async speak(text: string) {
        const trimmed = text.trim();
        if (!trimmed) return;

        setPreparing(true);
        setSpeaking(false);
        try {
          const blob = await speakVideo(trimmed);
          if (objectUrlRef.current) URL.revokeObjectURL(objectUrlRef.current);
          const url = URL.createObjectURL(blob);
          objectUrlRef.current = url;
          const video = videoRef.current;
          if (!video) throw new Error("Video element missing");

          video.src = url;
          video.load();
          setPreparing(false);
          setSpeaking(true);
          await video.play();
          await new Promise<void>((resolve, reject) => {
            video.onended = () => resolve();
            video.onerror = () => reject(new Error("Video playback failed"));
          });
        } catch (err) {
          setPreparing(false);
          setSpeaking(false);
          throw err;
        } finally {
          setSpeaking(false);
          setPreparing(false);
        }
      },
    }));

    const isPip = variant === "pip";
    const showPoster = !speaking && !preparing;

    return (
      <div className={`relative overflow-hidden bg-[#111] ${className}`}>
        {showPoster && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={poster}
            alt={`${RECRUITER_NAME}, your AI recruiter`}
            onError={() => setPoster(fallbackPortrait)}
            className={`absolute inset-0 h-full w-full object-cover ${
              isPip ? "object-top" : "object-[center_18%]"
            }`}
          />
        )}
        <video
          ref={videoRef}
          playsInline
          className={`h-full w-full object-cover ${isPip ? "object-top" : "object-[center_20%]"} ${
            showPoster ? "opacity-0" : "opacity-100"
          }`}
        />
        {preparing && (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-black/50">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-white/30 border-t-white" />
            <p className="mt-3 text-xs text-white/80">Preparing lip-sync video…</p>
          </div>
        )}
        <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/75 to-transparent px-3 py-2">
          <p className={`font-medium text-white ${isPip ? "text-xs" : "text-sm"}`}>{RECRUITER_NAME}</p>
          <p className="text-[10px] text-white/70">
            {preparing ? "Generating…" : speaking ? "Speaking…" : "Your AI recruiter"}
          </p>
        </div>
      </div>
    );
  },
);

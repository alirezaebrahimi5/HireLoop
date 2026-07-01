"use client";

import type { RefObject } from "react";

type Props = {
  videoRef: RefObject<HTMLVideoElement | null>;
  label: string;
  videoEnabled: boolean;
  audioEnabled: boolean;
  ready: boolean;
  placeholder?: string;
  mirror?: boolean;
  className?: string;
  fill?: boolean;
};

export function LocalVideo({
  videoRef,
  label,
  videoEnabled,
  audioEnabled,
  ready,
  placeholder = "?",
  mirror = true,
  className = "",
  fill = false,
}: Props) {
  const showVideo = ready && videoEnabled;
  const compact = className.includes("w-36") || className.includes("w-44");

  return (
    <div className={`relative overflow-hidden bg-[#3c4043] ${fill ? "" : "rounded-xl"} ${className}`}>
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        className={`absolute inset-0 h-full w-full object-cover ${mirror ? "-scale-x-100" : ""} ${
          showVideo ? "opacity-100" : "opacity-0"
        }`}
      />
      {!showVideo && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-[#3c4043]">
          <div className="flex h-16 w-16 items-center justify-center rounded-full bg-[#5f6368] text-2xl font-semibold text-white">
            {placeholder.charAt(0).toUpperCase()}
          </div>
          {!videoEnabled && ready && (
            <span className="text-xs text-[#9aa0a6]">Camera off</span>
          )}
          {!ready && (
            <span className="text-xs text-[#9aa0a6]">Starting camera…</span>
          )}
        </div>
      )}
      <div className={`absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/70 to-transparent ${compact ? "px-2 py-1" : "px-3 py-2"}`}>
        <p className={`font-medium text-white ${compact ? "text-[10px]" : "text-sm"}`}>{label}</p>
        {!compact && (
          <p className="text-[10px] text-white/70">
            {audioEnabled ? "Mic on" : "Mic muted"}
            {!videoEnabled ? " · Cam off" : ""}
          </p>
        )}
      </div>
      {ready && videoEnabled && (
        <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-[#34a853]" />
      )}
    </div>
  );
}

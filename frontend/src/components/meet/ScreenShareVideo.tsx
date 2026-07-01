"use client";

import type { RefObject } from "react";
import { IconPresentScreen } from "@/components/icons/MeetIcons";

type Props = {
  videoRef: RefObject<HTMLVideoElement | null>;
  sharing: boolean;
  ready: boolean;
  className?: string;
  fill?: boolean;
};

/** Screen preview tile — same layout as camera, object-contain for desktop capture. */
export function ScreenShareVideo({ videoRef, sharing, ready, className = "", fill }: Props) {
  const showVideo = ready && sharing;

  return (
    <div className={`relative overflow-hidden bg-[#3c4043] ${fill ? "" : "rounded-xl"} ${className}`}>
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        className={`absolute inset-0 h-full w-full object-contain bg-black ${
          showVideo ? "opacity-100" : "opacity-0"
        }`}
      />
      {!showVideo && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-[#2d2e30] px-4 text-center">
          <span className="flex h-12 w-12 items-center justify-center rounded-full bg-[#5f6368] text-[#e8eaed]">
            <IconPresentScreen className="h-6 w-6" />
          </span>
          <p className="text-sm text-[#9aa0a6]">Present your screen using the control below</p>
        </div>
      )}
      <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/70 to-transparent px-3 py-2">
        <p className="text-sm font-medium text-white">Screen</p>
        <p className="text-[10px] text-white/70">{sharing ? "Sharing" : "Not sharing"}</p>
      </div>
      {showVideo && (
        <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-[#34a853] ring-2 ring-[#202124]/50" />
      )}
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import { RECRUITER_NAME } from "@/components/meet/RecruiterPresenter";

type Props = {
  portraitUrl: string;
  fallbackPortrait?: string;
  speaking?: boolean;
  audioLevel?: number;
  className?: string;
  variant?: "main" | "pip";
};

/** Photo recruiter with subtle motion while neural TTS plays. */
export function PhotoRecruiterAvatar({
  portraitUrl,
  fallbackPortrait = "/recruiter/jordan.jpg",
  speaking = false,
  audioLevel = 0,
  className = "",
  variant = "pip",
}: Props) {
  const isMain = variant === "main";
  const mouthScale = speaking ? 1 + Math.min(audioLevel * 0.35, 0.12) : 1;
  const isRemote = portraitUrl.startsWith("http");
  const [poster, setPoster] = useState(portraitUrl);

  useEffect(() => {
    setPoster(portraitUrl);
  }, [portraitUrl]);

  return (
    <div className={`relative overflow-hidden bg-[#111] ${className}`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={poster}
        alt={`${RECRUITER_NAME}, your AI recruiter`}
        onError={() => setPoster(fallbackPortrait)}
        className={`absolute inset-0 h-full w-full object-cover transition-transform duration-150 ${
          isMain ? "object-[center_18%]" : "object-top"
        } ${speaking ? "scale-[1.02]" : "scale-100"}`}
        loading={isMain ? "eager" : "lazy"}
      />

      {speaking && (
        <>
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/20 via-transparent to-black/10" />
          <div
            className="pointer-events-none absolute left-1/2 top-[62%] h-3 w-8 -translate-x-1/2 rounded-full bg-black/25 blur-sm transition-transform duration-75"
            style={{ transform: `translateX(-50%) scaleY(${mouthScale})` }}
          />
          <div className="absolute left-1/2 top-[14%] flex -translate-x-1/2 gap-0.5">
            {[0, 1, 2, 3].map((i) => (
              <span
                key={i}
                className="recruiter-wave h-3 w-0.5 rounded-full bg-white/80"
                style={{ animationDelay: `${i * 0.12}s` }}
              />
            ))}
          </div>
        </>
      )}

      <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 to-transparent px-3 py-2">
        <p className={`font-medium text-white ${isMain ? "text-sm" : "text-xs"}`}>{RECRUITER_NAME}</p>
        <p className="text-[10px] text-white/70">
          {speaking ? "Speaking…" : "Your AI recruiter"}
        </p>
      </div>

      <style jsx>{`
        .recruiter-wave {
          animation: wave 0.45s ease-in-out infinite alternate;
        }
        @keyframes wave {
          from {
            transform: scaleY(0.35);
            opacity: 0.45;
          }
          to {
            transform: scaleY(1);
            opacity: 1;
          }
        }
      `}</style>
    </div>
  );
}

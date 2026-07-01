"use client";

import type { RefObject } from "react";
import { RecruiterPresenter, type RecruiterPresenterHandle } from "@/components/meet/RecruiterPresenter";
import { LocalVideo } from "@/components/meet/LocalVideo";
import { ScreenShareVideo } from "@/components/meet/ScreenShareVideo";

type Media = {
  videoRef: RefObject<HTMLVideoElement | null>;
  videoEnabled: boolean;
  audioEnabled: boolean;
  ready: boolean;
};

type Screen = {
  videoRef: RefObject<HTMLVideoElement | null>;
  sharing: boolean;
  ready: boolean;
};

type Props = {
  candidateName: string;
  media: Media;
  screen: Screen;
  recruiterRef?: RefObject<RecruiterPresenterHandle | null>;
  onRecruiterSpeakingChange?: (speaking: boolean) => void;
  dailyRoomUrl?: string | null;
  showAi?: boolean;
};

/** Meet-style stage — photoreal recruiter host; candidate in PiP. */
export function InterviewStage({
  candidateName,
  media,
  screen,
  recruiterRef,
  onRecruiterSpeakingChange,
  dailyRoomUrl,
  showAi = true,
}: Props) {
  if (dailyRoomUrl) {
    return (
      <iframe
        src={dailyRoomUrl}
        title="Video room"
        allow="camera; microphone; fullscreen; display-capture"
        className="h-full w-full border-0 bg-black"
      />
    );
  }

  const showScreenMain = screen.sharing && screen.ready;
  const recruiterMain = showAi && !showScreenMain;

  return (
    <div className="relative h-full w-full bg-[#1a1a1a]">
      <div className="absolute inset-0">
        {showScreenMain ? (
          <ScreenShareVideo
            videoRef={screen.videoRef}
            sharing={screen.sharing}
            ready={screen.ready}
            className="h-full w-full rounded-none"
            fill
          />
        ) : recruiterMain && recruiterRef ? (
          <RecruiterPresenter
            ref={recruiterRef}
            variant="main"
            className="h-full w-full"
            onSpeakingChange={onRecruiterSpeakingChange}
          />
        ) : (
          <LocalVideo
            videoRef={media.videoRef}
            label={candidateName}
            videoEnabled={media.videoEnabled}
            audioEnabled={media.audioEnabled}
            ready={media.ready}
            placeholder={candidateName}
            className="h-full w-full rounded-none"
            fill
          />
        )}
      </div>

      <div className="absolute bottom-4 right-4 flex flex-row gap-2">
        {(recruiterMain || showScreenMain) && (
          <LocalVideo
            videoRef={media.videoRef}
            label={candidateName}
            videoEnabled={media.videoEnabled}
            audioEnabled={media.audioEnabled}
            ready={media.ready}
            placeholder={candidateName}
            className="h-24 w-36 shrink-0 shadow-2xl ring-2 ring-white/10 sm:h-28 sm:w-44"
            mirror
          />
        )}
        {showAi && showScreenMain && recruiterRef && (
          <RecruiterPresenter
            ref={recruiterRef}
            variant="pip"
            className="h-24 w-36 shrink-0 shadow-2xl ring-2 ring-white/10 sm:h-28 sm:w-44"
            onSpeakingChange={onRecruiterSpeakingChange}
          />
        )}
        {!recruiterMain && !showScreenMain && screen.sharing && (
          <ScreenShareVideo
            videoRef={screen.videoRef}
            sharing={screen.sharing}
            ready={screen.ready}
            className="h-24 w-36 shrink-0 shadow-2xl ring-2 ring-white/10 sm:h-28 sm:w-44"
          />
        )}
      </div>
    </div>
  );
}

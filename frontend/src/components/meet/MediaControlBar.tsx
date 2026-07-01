"use client";

import {
  IconMic,
  IconMicOff,
  IconPresentScreen,
  IconStopPresent,
  IconVideocam,
  IconVideocamOff,
} from "@/components/icons/MeetIcons";

type Props = {
  videoEnabled: boolean;
  audioEnabled: boolean;
  onToggleVideo: () => void;
  onToggleAudio: () => void;
  screenSharing?: boolean;
  onToggleScreen?: () => void;
  variant?: "inline" | "floating";
};

export function MediaControlBar({
  videoEnabled,
  audioEnabled,
  onToggleVideo,
  onToggleAudio,
  screenSharing = false,
  onToggleScreen,
  variant = "inline",
}: Props) {
  const wrap =
    variant === "floating"
      ? "gap-2 rounded-full bg-[#202124]/90 px-3 py-2.5 shadow-lg backdrop-blur-md"
      : "gap-2";

  return (
    <div className={`flex items-center justify-center ${wrap}`}>
      <MeetControl
        danger={!audioEnabled}
        label={audioEnabled ? "Turn off microphone" : "Turn on microphone"}
        onClick={onToggleAudio}
      >
        {audioEnabled ? <IconMic /> : <IconMicOff />}
      </MeetControl>
      <MeetControl
        danger={!videoEnabled}
        label={videoEnabled ? "Turn off camera" : "Turn on camera"}
        onClick={onToggleVideo}
      >
        {videoEnabled ? <IconVideocam /> : <IconVideocamOff />}
      </MeetControl>
      {onToggleScreen && (
        <MeetControl
          highlight={screenSharing}
          label={screenSharing ? "Stop presenting" : "Present now"}
          onClick={onToggleScreen}
        >
          {screenSharing ? <IconStopPresent /> : <IconPresentScreen />}
        </MeetControl>
      )}
    </div>
  );
}

function MeetControl({
  children,
  label,
  onClick,
  danger,
  highlight,
}: {
  children: React.ReactNode;
  label: string;
  onClick: () => void;
  danger?: boolean;
  highlight?: boolean;
}) {
  let bg = "bg-[#3c4043] hover:bg-[#4a4d51] text-[#e8eaed]";
  if (danger) bg = "bg-[#ea4335] hover:bg-[#d93025] text-white";
  if (highlight) bg = "bg-[#1a73e8] hover:bg-[#1765cc] text-white";

  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={onClick}
      className={`flex h-10 w-10 items-center justify-center rounded-full transition ${bg}`}
    >
      {children}
    </button>
  );
}

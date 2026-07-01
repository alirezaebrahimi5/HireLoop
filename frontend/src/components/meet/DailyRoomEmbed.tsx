"use client";

type Props = {
  roomUrl: string;
  className?: string;
};

/** Daily.co iframe embed when production video is configured. */
export function DailyRoomEmbed({ roomUrl, className = "" }: Props) {
  return (
    <iframe
      src={roomUrl}
      title="Daily video room"
      allow="camera; microphone; fullscreen; display-capture"
      className={`w-full rounded-xl border border-[#3c4043] bg-black ${className}`}
      style={{ minHeight: 200 }}
    />
  );
}

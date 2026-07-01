"use client";

import { use, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { BrandLogo } from "@/components/BrandLogo";
import { copyMeetLink } from "@/lib/meet";
import { useMediaStream } from "@/hooks/useMediaStream";
import { useScreenShare } from "@/hooks/useScreenShare";
import { InterviewStage } from "@/components/meet/InterviewStage";
import { MediaControlBar } from "@/components/meet/MediaControlBar";
import type { MeetLobby } from "@/lib/types";

export default function MeetLobbyClient({ params }: { params: Promise<{ roomId: string }> }) {
  const { roomId } = use(params);
  const router = useRouter();
  const searchParams = useSearchParams();
  const simulate = searchParams.get("simulate") === "1";

  const [lobby, setLobby] = useState<MeetLobby | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const media = useMediaStream({ autoStart: true });
  const screen = useScreenShare();

  useEffect(() => {
    api
      .meetLobby(roomId)
      .then(setLobby)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Meeting not found."));
  }, [roomId]);

  async function handleCopy() {
    if (!lobby) return;
    const ok = await copyMeetLink(lobby.meeting_url);
    if (ok) {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    }
  }

  function handleJoin() {
    if (!lobby || !media.ready) return;
    const qs = simulate ? "?simulate=1&from=meet" : "?from=meet";
    router.push(`${lobby.join_path}${qs}`);
  }

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center px-4">
        <div className="max-w-md rounded-2xl bg-[#292a2d] p-8 text-center shadow-xl">
          <p className="text-lg font-medium">Meeting not found</p>
          <p className="mt-2 text-sm text-[#9aa0a6]">{error}</p>
        </div>
      </div>
    );
  }

  if (!lobby) {
    return (
      <div className="flex min-h-screen items-center justify-center text-[#9aa0a6]">
        Loading meeting…
      </div>
    );
  }

  const completed = lobby.status === "completed";
  const canJoin = !completed && media.ready;

  return (
    <div className="flex min-h-screen flex-col">
      <header className="flex shrink-0 items-center justify-between border-b border-[#3c4043] px-4 py-3 sm:px-6">
        <BrandLogo href="/" dark size="sm" />
        <button
          type="button"
          onClick={() => void handleCopy()}
          className="rounded-full border border-[#5f6368] px-3 py-1.5 text-xs hover:bg-[#3c4043]"
        >
          {copied ? "Copied" : "Copy link"}
        </button>
      </header>

      <main className="relative flex min-h-0 flex-1 flex-col">
        <div className="relative min-h-[50vh] flex-1">
          <InterviewStage
            candidateName={lobby.candidate_name}
            media={media}
            screen={screen}
            showAi={false}
          />

          {(media.error || screen.error) && (
            <div className="absolute left-4 top-4 max-w-sm rounded-lg bg-amber-900/90 px-3 py-2 text-xs text-amber-100">
              {media.error || screen.error}
            </div>
          )}

          <div className="absolute bottom-6 left-1/2 z-10 -translate-x-1/2">
            <MediaControlBar
              variant="floating"
              videoEnabled={media.videoEnabled}
              audioEnabled={media.audioEnabled}
              onToggleVideo={media.toggleVideo}
              onToggleAudio={media.toggleAudio}
              screenSharing={screen.sharing}
              onToggleScreen={() => void screen.toggle()}
            />
          </div>
        </div>

        <div className="shrink-0 border-t border-[#3c4043] bg-[#292a2d] px-4 py-6 text-center">
          <p className="text-xs font-medium uppercase tracking-wide text-[#9aa0a6]">
            {lobby.job_title}
          </p>
          <h1 className="mt-2 text-xl font-normal text-white">
            {completed ? "Interview finished" : "Ready to join?"}
          </h1>
          <p className="mt-2 text-sm text-[#9aa0a6]">
            {completed
              ? "This link is no longer active."
              : "Your camera fills the screen. Share your display to present — it takes the main view, with you in the corner."}
          </p>
          {!completed && (
            <button
              type="button"
              disabled={!canJoin}
              onClick={handleJoin}
              className="mt-5 rounded-full bg-[#8ab4f8] px-10 py-3 text-base font-semibold text-[#202124] hover:bg-[#aecbfa] disabled:opacity-40"
            >
              {media.ready ? "Join now" : "Allow camera & mic"}
            </button>
          )}
        </div>
      </main>
    </div>
  );
}

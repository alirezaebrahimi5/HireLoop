/** Helpers for Google Meet-style shareable interview links. */

export const MEET_ROOM_PREFIX = "hireloop-room-";

export function roomIdForInterview(interviewId: number): string {
  return `${MEET_ROOM_PREFIX}${interviewId}`;
}

export function meetPathForInterview(interview: {
  id: number;
  video_session?: { room_id?: string | null } | null;
}): string {
  const roomId = interview.video_session?.room_id ?? roomIdForInterview(interview.id);
  return `/meet/${roomId}`;
}

export function meetUrlForInterview(interview: {
  id: number;
  meeting_link?: string | null;
  video_session?: { meeting_url?: string | null; room_id?: string | null } | null;
}): string {
  if (interview.meeting_link) return interview.meeting_link;
  if (interview.video_session?.meeting_url) return interview.video_session.meeting_url;
  if (typeof window !== "undefined") {
    return `${window.location.origin}${meetPathForInterview(interview)}`;
  }
  return meetPathForInterview(interview);
}

export async function copyMeetLink(url: string): Promise<boolean> {
  if (typeof navigator === "undefined" || !navigator.clipboard) return false;
  try {
    await navigator.clipboard.writeText(url);
    return true;
  } catch {
    return false;
  }
}

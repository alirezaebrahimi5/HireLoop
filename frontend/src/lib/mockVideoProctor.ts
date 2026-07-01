/** Mock video-call STT chunks and proctor signals for demo interviews. */

export interface ProctorEvent {
  type: string;
  detail: string;
  severity?: string;
}

export function mockProctorEvents(profile: "clean" | "cheater" | "screen_cheat"): ProctorEvent[] {
  if (profile === "screen_cheat") {
    return [
      { type: "screen_share_started", detail: "Candidate started screen share" },
      {
        type: "screen_ai_tool",
        detail: "ChatGPT window detected on shared screen during answer",
        severity: "high",
      },
      {
        type: "script_reading",
        detail: "Monotone speech pattern suggests reading from script",
        severity: "medium",
      },
    ];
  }
  if (profile === "cheater") {
    return [
      { type: "tab_switch", detail: "Switched to stackoverflow.com" },
      { type: "tab_switch", detail: "Switched to chat.openai.com" },
      { type: "tab_switch", detail: "Returned to interview tab" },
      { type: "tab_switch", detail: "Switched to notes.google.com" },
      { type: "tab_switch", detail: "Switched to chat.openai.com" },
      { type: "gaze_off_camera", detail: "Looked off-camera for 18s during technical question" },
    ];
  }
  return [];
}

/** Split answer into STT-style streaming chunks for live transcript UX. */
export function speechChunks(text: string): string[] {
  const words = text.split(/\s+/).filter(Boolean);
  if (words.length <= 8) return [text];
  const chunks: string[] = [];
  for (let i = 0; i < words.length; i += 6) {
    chunks.push(words.slice(i, i + 6).join(" "));
  }
  return chunks;
}

export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

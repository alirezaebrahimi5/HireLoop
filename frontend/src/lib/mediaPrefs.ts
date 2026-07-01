/** Persist mic/camera prefs across meet lobby → interview navigation. */

const KEY = "hireloop-media-prefs";

export type MediaPrefs = {
  video: boolean;
  audio: boolean;
};

const DEFAULT: MediaPrefs = { video: true, audio: true };

export function loadMediaPrefs(): MediaPrefs {
  if (typeof window === "undefined") return DEFAULT;
  try {
    const raw = sessionStorage.getItem(KEY);
    if (!raw) return DEFAULT;
    const parsed = JSON.parse(raw) as MediaPrefs;
    return {
      video: parsed.video !== false,
      audio: parsed.audio !== false,
    };
  } catch {
    return DEFAULT;
  }
}

export function saveMediaPrefs(prefs: MediaPrefs): void {
  if (typeof window === "undefined") return;
  sessionStorage.setItem(KEY, JSON.stringify(prefs));
}

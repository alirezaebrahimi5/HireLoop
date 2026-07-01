"use client";

import { useState } from "react";
import { copyMeetLink } from "@/lib/meet";

type Props = {
  url: string;
  title?: string;
  compact?: boolean;
};

export function MeetLinkCard({ url, title = "Interview meet link", compact = false }: Props) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    const ok = await copyMeetLink(url);
    if (ok) {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    }
  }

  if (compact) {
    return (
      <div className="flex flex-wrap items-center gap-2">
        <input
          readOnly
          value={url}
          className="input min-w-0 flex-1 font-mono text-xs"
          aria-label="Meet link"
          onFocus={(e) => e.target.select()}
        />
        <button type="button" className="btn-secondary shrink-0" onClick={() => void handleCopy()}>
          {copied ? "Copied!" : "Copy link"}
        </button>
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-emerald-200 bg-emerald-50/80 p-4">
      <p className="text-sm font-semibold text-emerald-900">{title}</p>
      <p className="mt-1 text-xs text-emerald-800">
        Share this link with the candidate — they can join like Google Meet (no login required).
      </p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <input
          readOnly
          value={url}
          className="input min-w-0 flex-1 font-mono text-xs"
          aria-label="Meet link"
          onFocus={(e) => e.target.select()}
        />
        <button type="button" className="btn-primary shrink-0" onClick={() => void handleCopy()}>
          {copied ? "Copied!" : "Copy link"}
        </button>
        <a href={url} target="_blank" rel="noopener noreferrer" className="btn-secondary shrink-0">
          Open lobby
        </a>
      </div>
    </div>
  );
}

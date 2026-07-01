"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Interview } from "@/lib/types";
import { Card } from "@/components/ui";

const STATUS_LABEL: Record<string, string> = {
  invite_sent: "Sending meet invite…",
  waiting_candidate: "Invite sent — waiting for candidate to join",
  interviewing: "AI is conducting the interview",
  completed: "Interview complete",
  failed: "Agent encountered an error",
};

type Props = {
  interviewId: number;
  onComplete?: (interview: Interview) => void;
};

export function AgentStatusCard({ interviewId, onComplete }: Props) {
  const [interview, setInterview] = useState<Interview | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;

    async function poll() {
      try {
        const i = await api.getInterview(interviewId);
        if (cancelled) return;
        setInterview(i);
        const agentStatus = i.video_session?.agent?.status;
        if (i.status === "completed" || agentStatus === "completed" || agentStatus === "failed") {
          onComplete?.(i);
          return;
        }
        timer = setTimeout(() => void poll(), 1500);
      } catch {
        if (!cancelled) timer = setTimeout(() => void poll(), 2500);
      }
    }

    void poll();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [interviewId, onComplete]);

  const agent = interview?.video_session?.agent;
  const status = agent?.status ?? "invite_sent";
  const label = STATUS_LABEL[status] ?? "AI agent working…";

  return (
    <Card className="border-violet-200 bg-violet-50/60">
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-violet-600 text-sm text-white">
          AI
        </span>
        <div className="min-w-0 flex-1">
          <p className="font-semibold text-violet-950">Autonomous AI agent</p>
          <p className="mt-1 text-sm text-violet-800">{label}</p>
          {agent?.meet_url && status !== "completed" && (
            <p className="mt-2 truncate font-mono text-xs text-violet-700">{agent.meet_url}</p>
          )}
          {interview?.status === "completed" && interview.recommendation && (
            <p className="mt-2 text-sm text-violet-900">
              Result: <strong>{interview.recommendation}</strong>
              {interview.overall_score != null && ` · ${Math.round(interview.overall_score)}/100`}
            </p>
          )}
        </div>
      </div>
    </Card>
  );
}

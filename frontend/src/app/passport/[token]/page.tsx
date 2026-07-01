"use client";

import { use, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { PassportPublic } from "@/lib/types";
import { Card, ErrorNote, RecommendationBadge, ScoreBar } from "@/components/ui";

export default function PassportPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const [passport, setPassport] = useState<PassportPublic | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .verifyPassport(token)
      .then(setPassport)
      .catch((e) =>
        setError(e instanceof ApiError && e.status === 404 ? "Passport not found." : "Could not verify passport."),
      );
  }, [token]);

  if (error) return <div className="mx-auto max-w-lg"><ErrorNote message={error} /></div>;
  if (!passport) return <p className="text-slate-400">Verifying…</p>;

  return (
    <div className="mx-auto max-w-lg space-y-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Interview Passport</h1>
        <p className="mt-1 text-sm text-slate-600">
          A verified, portable screening result issued by HireLoop.
        </p>
      </div>
      <Card>
        <div className="flex items-center justify-between">
          <div>
            <div className="text-lg font-semibold">{passport.candidate_name}</div>
            <div className="text-sm text-slate-500">Screened for: {passport.job_title}</div>
          </div>
          <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
            verified
          </span>
        </div>

        <div className="mt-4 flex items-center gap-3">
          <ScoreBar score={passport.overall_score} />
          <RecommendationBadge value={passport.recommendation} />
        </div>

        <h2 className="mt-5 text-sm font-semibold">Scorecard</h2>
        <ul className="mt-2 space-y-2">
          {(passport.criteria_scores ?? []).map((c) => (
            <li key={c.name} className="flex items-center justify-between text-sm">
              <span>
                {c.name} <span className="text-slate-400">×{c.weight}</span>
              </span>
              <ScoreBar score={c.score} />
            </li>
          ))}
        </ul>

        <p className="mt-5 text-xs text-slate-400">
          Issued {new Date(passport.issued_at).toLocaleDateString()} · shared with the
          candidate’s consent.
        </p>
      </Card>
    </div>
  );
}

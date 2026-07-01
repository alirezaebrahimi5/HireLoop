"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { PipelineCandidate, PipelineSummary } from "@/lib/types";
import { Pagination } from "@/components/Pagination";
import { RequireAuth } from "@/components/RequireAuth";
import { Card, ErrorNote, RecommendationBadge, ScoreBar } from "@/components/ui";

type Filter = "action" | "all" | "live";

const PAGE_SIZE = 20;

export default function PipelinePage() {
  return (
    <RequireAuth>
      <Pipeline />
    </RequireAuth>
  );
}

function Pipeline() {
  const [summary, setSummary] = useState<PipelineSummary | null>(null);
  const [items, setItems] = useState<PipelineCandidate[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [filter, setFilter] = useState<Filter>("action");
  const [q, setQ] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function load(p = page) {
    try {
      const res = await api.pipelineCandidates({
        page: p,
        pageSize: PAGE_SIZE,
        q: q.trim() || undefined,
        needsAction: filter === "action",
        status: filter === "live" ? "in_progress" : undefined,
      });
      setItems(res.items);
      setTotal(res.total);
      setPages(res.pages);
      setPage(res.page);
      setSummary(res.summary);
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load pipeline.");
    }
  }

  useEffect(() => {
    setPage(1);
    void load(1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter]);

  useEffect(() => {
    void load(page);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Pipeline</h1>
        <p className="mt-1 text-sm text-slate-600">
          Your hiring queue — decide, review, and open interviews.
        </p>
      </div>

      {summary && (
        <div className="grid gap-3 sm:grid-cols-4">
          <Stat n={summary.needs_decision} label="Need decision" />
          <Stat n={summary.in_progress} label="Live interviews" />
          <Stat n={summary.integrity_review} label="Integrity flags" />
          <Stat n={summary.open_appeals} label="Open appeals" href="/appeals" />
        </div>
      )}

      {error && <ErrorNote message={error} />}

      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex gap-1 rounded-lg bg-slate-100 p-1">
            {(
              [
                ["action", "Action needed"],
                ["live", "Live"],
                ["all", "All"],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                type="button"
                onClick={() => setFilter(id)}
                className={`rounded-md px-3 py-1.5 text-sm font-medium ${
                  filter === id ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
          <form
            className="flex gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              setPage(1);
              void load(1);
            }}
          >
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search…"
              className="input w-48"
              aria-label="Search"
            />
          </form>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[640px] text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-xs uppercase text-slate-500">
                <th className="py-2">Candidate</th>
                <th className="py-2">Role</th>
                <th className="py-2">Score</th>
                <th className="py-2">Status</th>
                <th className="py-2" />
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.interview_id} className="border-b border-slate-50 hover:bg-slate-50/80">
                  <td className="py-3">
                    <div className="font-medium">{c.candidate_name}</div>
                    <div className="text-xs text-slate-500">{c.candidate_email}</div>
                  </td>
                  <td className="py-3 text-slate-600">{c.job_title}</td>
                  <td className="py-3">
                    {c.overall_score != null ? (
                      <ScoreBar score={c.overall_score} />
                    ) : (
                      <span className="text-xs text-slate-400">{c.agent_status ?? "scheduled"}</span>
                    )}
                  </td>
                  <td className="py-3">
                    <RecommendationBadge value={c.recommendation} />
                  </td>
                  <td className="py-3 text-right">
                    <Link
                      href={`/interviews/${c.interview_id}`}
                      className="text-sm font-medium text-brand-600 hover:underline"
                    >
                      Open
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {items.length === 0 && (
            <p className="py-8 text-center text-sm text-slate-500">No candidates in this view.</p>
          )}
        </div>

        <Pagination
          className="mt-4"
          page={page}
          pages={pages}
          total={total}
          pageSize={PAGE_SIZE}
          onPageChange={setPage}
        />
      </Card>
    </div>
  );
}

function Stat({ n, label, href }: { n: number; label: string; href?: string }) {
  const inner = (
    <>
      <p className="text-2xl font-semibold tabular-nums">{n}</p>
      <p className="text-xs text-slate-500">{label}</p>
    </>
  );
  if (href) {
    return (
      <Link href={href} className="rounded-xl border border-slate-200 bg-white p-4 hover:border-brand-200">
        {inner}
      </Link>
    );
  }
  return <div className="rounded-xl border border-slate-200 bg-white p-4">{inner}</div>;
}

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { AnalyticsOverview, RoiMetrics } from "@/lib/types";
import { Card, ErrorNote, LinkButton, ScoreBar } from "@/components/ui";
import { RequireAuth } from "@/components/RequireAuth";

export default function AnalyzePage() {
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [roi, setRoi] = useState<RoiMetrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.analyticsOverview(), api.analyticsRoi()])
      .then(([overview, roiData]) => {
        setData(overview);
        setRoi(roiData);
      })
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load analytics."));
  }, []);

  const funnelTotal =
    (data?.funnel.advance ?? 0) + (data?.funnel.review ?? 0) + (data?.funnel.reject ?? 0);

  return (
    <RequireAuth>
      <div className="space-y-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">Analyze</h1>
            <p className="mt-1 text-sm text-slate-600">
              Org-wide hiring analytics — validity, fairness, funnel, and mock AI status.
            </p>
          </div>
          {data && (
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
              AI: {data.ai_mode}
            </span>
          )}
        </div>

        {error && <ErrorNote message={error} />}

        {data === null && !error && <p className="text-sm text-slate-400">Loading analytics…</p>}

        {data && (
          <>
            {roi && (
              <Card className="border-brand-200 bg-gradient-to-br from-brand-50 to-white">
                <h2 className="text-base font-semibold text-brand-900">ROI estimate</h2>
                <p className="mt-2 text-lg text-slate-800">{roi.headline}</p>
                <div className="mt-4 grid gap-4 sm:grid-cols-3">
                  <Kpi label="Hours saved" value={roi.estimated_hours_saved} />
                  <Kpi label="Advance rate" value={`${roi.advance_rate_pct}%`} />
                  <Kpi
                    label="Cost / screen"
                    value={
                      roi.estimated_cost_per_screen_usd != null
                        ? `$${roi.estimated_cost_per_screen_usd}`
                        : "—"
                    }
                    hint={`${roi.minutes_per_manual_screen} min manual baseline`}
                  />
                </div>
              </Card>
            )}

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Kpi label="Open roles" value={data.summary.jobs} />
              <Kpi label="Interviews" value={data.summary.interviews} />
              <Kpi label="Completed" value={data.summary.completed} />
              <Kpi
                label="Avg score"
                value={data.summary.avg_score ?? "—"}
                hint={`${data.summary.in_progress} in progress`}
              />
              <Kpi label="Outcomes logged" value={data.summary.outcomes_recorded} />
              <Kpi label="Demographics" value={data.summary.demographics_captured} />
              <Kpi label="Passports" value={data.summary.passports_issued} />
              <Kpi
                label="Open appeals"
                value={data.summary.open_appeals}
                hint={
                  data.summary.jobs_with_adverse_impact
                    ? `${data.summary.jobs_with_adverse_impact} roles flagged for impact`
                    : "No adverse impact flags"
                }
              />
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <h2 className="text-base font-semibold">Recommendation funnel</h2>
                <p className="mt-1 text-xs text-slate-500">{funnelTotal} scored interviews</p>
                <div className="mt-4 space-y-3">
                  <FunnelBar label="Advance" count={data.funnel.advance} total={funnelTotal} color="bg-emerald-500" />
                  <FunnelBar label="Review" count={data.funnel.review} total={funnelTotal} color="bg-amber-500" />
                  <FunnelBar label="Reject" count={data.funnel.reject} total={funnelTotal} color="bg-rose-500" />
                </div>
              </Card>

              <Card>
                <h2 className="text-base font-semibold">Validity loop</h2>
                <p className="mt-1 text-xs text-slate-500">
                  Average Pearson correlation (score vs recorded outcome) across roles with enough data.
                </p>
                <p className="mt-6 text-3xl font-semibold tabular-nums text-brand-700">
                  {data.summary.avg_validity_correlation ?? "—"}
                </p>
                <p className="mt-2 text-sm text-slate-600">
                  {data.summary.outcomes_recorded} outcomes recorded · mock heuristic scoring only
                </p>
              </Card>
            </div>

            <Card>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-base font-semibold">By role</h2>
                <LinkButton href="/jobs">View all jobs</LinkButton>
              </div>
              {data.jobs.length === 0 ? (
                <p className="mt-4 text-sm text-slate-500">
                  No jobs yet. Log in as the demo user or create a role to populate analytics.
                </p>
              ) : (
                <div className="mt-4 overflow-x-auto">
                  <table className="w-full min-w-[640px] text-left text-sm">
                    <thead>
                      <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                        <th className="py-2 pr-4">Role</th>
                        <th className="py-2 pr-4">Candidates</th>
                        <th className="py-2 pr-4">Avg score</th>
                        <th className="py-2 pr-4">Validity r</th>
                        <th className="py-2">Flags</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.jobs.map((job) => (
                        <tr key={job.job_id} className="border-b border-slate-100">
                          <td className="py-3 pr-4">
                            <Link
                              href={`/jobs/${job.job_id}`}
                              className="font-medium text-brand-700 hover:underline"
                            >
                              {job.title}
                            </Link>
                            <span className="ml-2 text-xs text-slate-400">{job.vertical}</span>
                          </td>
                          <td className="py-3 pr-4 tabular-nums">{job.candidate_count}</td>
                          <td className="py-3 pr-4">
                            {job.avg_score != null ? <ScoreBar score={job.avg_score} /> : "—"}
                          </td>
                          <td className="py-3 pr-4 tabular-nums">
                            {job.validity_sufficient ? (job.validity_correlation ?? "—") : "n<3"}
                          </td>
                          <td className="py-3">
                            {job.has_adverse_impact ? (
                              <span className="rounded-full bg-rose-100 px-2 py-0.5 text-xs font-medium text-rose-800">
                                adverse impact
                              </span>
                            ) : (
                              <span className="text-xs text-slate-400">ok</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          </>
        )}
      </div>
    </RequireAuth>
  );
}

function Kpi({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <Card className="!p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-semibold tabular-nums">{value}</p>
      {hint && <p className="mt-1 text-xs text-slate-400">{hint}</p>}
    </Card>
  );
}

function FunnelBar({
  label,
  count,
  total,
  color,
}: {
  label: string;
  count: number;
  total: number;
  color: string;
}) {
  const pct = total > 0 ? Math.round((count / total) * 100) : 0;
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs text-slate-600">
        <span>{label}</span>
        <span className="tabular-nums">
          {count} ({pct}%)
        </span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-slate-200">
        <div className={`h-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

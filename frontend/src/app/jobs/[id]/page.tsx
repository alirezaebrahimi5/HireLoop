"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { mockCandidateIdentity, mockResume } from "@/lib/mockInterview";
import { meetUrlForInterview } from "@/lib/meet";
import type { AdverseImpactReport, CandidateRanking, Job, ValidityReport } from "@/lib/types";
import { MeetLinkCard } from "@/components/MeetLinkCard";
import { AgentStatusCard } from "@/components/AgentStatusCard";
import { RequireAuth } from "@/components/RequireAuth";
import { Pagination } from "@/components/Pagination";
import {
  Button,
  Card,
  ErrorNote,
  LinkButton,
  RecommendationBadge,
  ScoreBar,
} from "@/components/ui";

export default function JobDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return (
    <RequireAuth>
      <JobDetail jobId={Number(id)} />
    </RequireAuth>
  );
}

function JobDetail({ jobId }: { jobId: number }) {
  const router = useRouter();
  const [job, setJob] = useState<Job | null>(null);
  const [candidates, setCandidates] = useState<CandidateRanking[]>([]);
  const [impact, setImpact] = useState<AdverseImpactReport | null>(null);
  const [validity, setValidity] = useState<ValidityReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [resume, setResume] = useState("");
  const [starting, setStarting] = useState(false);
  const [mockStarting, setMockStarting] = useState(false);
  const [lastMeetLink, setLastMeetLink] = useState<string | null>(null);
  const [activeAgentId, setActiveAgentId] = useState<number | null>(null);
  const [tab, setTab] = useState<"candidates" | "invite">("candidates");
  const [candPage, setCandPage] = useState(1);
  const [candPages, setCandPages] = useState(1);
  const [candTotal, setCandTotal] = useState(0);
  const CAND_PAGE_SIZE = 10;

  async function loadCandidates(page = candPage) {
    const c = await api.rankedCandidates(jobId, page, CAND_PAGE_SIZE);
    setCandidates(c.items);
    setCandTotal(c.total);
    setCandPages(c.pages);
    setCandPage(c.page);
  }

  async function load(page = candPage) {
    try {
      const [j, ai, val] = await Promise.all([
        api.getJob(jobId),
        api.adverseImpact(jobId),
        api.validity(jobId),
      ]);
      setJob(j);
      setImpact(ai);
      setValidity(val);
      await loadCandidates(page);
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load job.");
    }
  }

  useEffect(() => {
    void load(candPage);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobId, candPage]);

  async function runMockInterview() {
    if (!job) return;
    setMockStarting(true);
    setError(null);
    try {
      const candidate = mockCandidateIdentity(job.title);
      const interview = await api.startInterview(
        jobId,
        candidate.name,
        candidate.email,
        mockResume(job.title),
        true,
      );
      setActiveAgentId(interview.id);
      setLastMeetLink(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start mock interview.");
      setMockStarting(false);
    }
  }

  async function startInterview(e: React.FormEvent) {
    e.preventDefault();
    setStarting(true);
    setError(null);
    try {
      const interview = await api.startInterview(
        jobId,
        name,
        email,
        resume.trim() || null,
        true,
      );
      setActiveAgentId(interview.id);
      setLastMeetLink(meetUrlForInterview(interview));
      setName("");
      setEmail("");
      setResume("");
      await loadCandidates(1);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start interview.");
    } finally {
      setStarting(false);
    }
  }

  async function exportCsv() {
    try {
      const text = await api.exportCsv(jobId);
      const blob = new Blob([text], { type: "text/csv" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `job-${jobId}-candidates.csv`;
      a.click();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not export.");
    }
  }

  if (!job) {
    return error ? <ErrorNote message={error} /> : <p className="text-slate-400">Loading…</p>;
  }


  return (
    <div className="space-y-6">
      <div>
        <Link href="/jobs" className="text-sm text-brand-600 hover:underline">
          ← Jobs
        </Link>
        <h1 className="mt-2 text-2xl font-semibold">{job.title}</h1>
        <p className="mt-1 text-sm text-slate-500">
          {job.vertical} · threshold {job.threshold} · {candTotal} candidates
        </p>
      </div>

      {error && <ErrorNote message={error} />}

      {activeAgentId && (
        <AgentStatusCard
          interviewId={activeAgentId}
          onComplete={() => {
            void loadCandidates(1);
            setMockStarting(false);
          }}
        />
      )}

      <div className="flex gap-1 rounded-lg bg-slate-100 p-1 w-fit">
        <button
          type="button"
          onClick={() => setTab("candidates")}
          className={`rounded-md px-4 py-1.5 text-sm font-medium ${
            tab === "candidates" ? "bg-white shadow-sm" : "text-slate-600"
          }`}
        >
          Candidates
        </button>
        <button
          type="button"
          onClick={() => setTab("invite")}
          className={`rounded-md px-4 py-1.5 text-sm font-medium ${
            tab === "invite" ? "bg-white shadow-sm" : "text-slate-600"
          }`}
        >
          Invite
        </button>
      </div>

      {tab === "invite" ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <h2 className="font-semibold">Start AI interview</h2>
            <p className="mt-1 text-xs text-slate-500">
              The agent emails a meet link, runs the interview, and scores automatically.
            </p>
            <form className="mt-4 space-y-3" onSubmit={(e) => void startInterview(e)}>
              <input required value={name} onChange={(e) => setName(e.target.value)} placeholder="Name" className="input" />
              <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" className="input" />
              <textarea
                value={resume}
                onChange={(e) => setResume(e.target.value)}
                placeholder="Resume (optional)"
                rows={3}
                className="input resize-y text-sm"
              />
              <div className="flex flex-wrap gap-2">
                <Button type="submit" disabled={starting || mockStarting}>
                  {starting ? "Starting…" : "Start interview"}
                </Button>
                <Button type="button" variant="ghost" onClick={() => void runMockInterview()} disabled={mockStarting}>
                  Demo
                </Button>
              </div>
            </form>
            {lastMeetLink && !activeAgentId && (
              <div className="mt-4">
                <MeetLinkCard url={lastMeetLink} compact />
              </div>
            )}
          </Card>
          <Card>
            <h2 className="font-semibold">Rubric</h2>
            <ul className="mt-3 space-y-2 text-sm text-slate-600">
              {job.rubric.map((c) => (
                <li key={c.name} className="rounded-lg bg-slate-50 px-3 py-2">
                  <span className="font-medium text-slate-800">{c.name}</span>
                  <span className="text-slate-400"> · ×{c.weight}</span>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      ) : (
        <Card>
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-semibold">Ranked candidates</h2>
            {candTotal > 0 && (
              <Button variant="ghost" onClick={exportCsv}>
                Export
              </Button>
            )}
          </div>
          {candTotal === 0 ? (
            <p className="mt-4 text-sm text-slate-500">
              No candidates yet. Click <strong>Try mock interview</strong> to walk through the flow as a candidate.
            </p>
          ) : (
            <>
              <div className="mt-4 overflow-x-auto">
              <table className="w-full min-w-[720px] text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-left text-xs uppercase text-slate-500">
                    <th className="pb-2 pr-4">Candidate</th>
                    <th className="pb-2 pr-4">Overall</th>
                    <th className="pb-2 pr-4">Tech</th>
                    <th className="pb-2 pr-4">Soft</th>
                    <th className="pb-2 pr-4">Integrity</th>
                    <th className="pb-2 pr-4">AI rec</th>
                    <th className="pb-2 pr-4">Decision</th>
                    <th className="pb-2"></th>
                  </tr>
                </thead>
                <tbody>
                  {candidates.map((c) => (
                    <tr key={c.interview_id} className="border-b border-slate-100 hover:bg-slate-50/50">
                      <td className="py-3 pr-4">
                        <div className="font-medium">{c.candidate_name}</div>
                        <div className="text-xs text-slate-500">{c.candidate_email}</div>
                      </td>
                      <td className="py-3 pr-4">
                        {c.overall_score === null ? (
                          <span className="badge-muted">{c.status}</span>
                        ) : (
                          <ScoreBar score={c.overall_score} />
                        )}
                      </td>
                      <td className="py-3 pr-4 text-xs tabular-nums text-slate-600">
                        {c.technical_score ?? "—"}
                      </td>
                      <td className="py-3 pr-4 text-xs tabular-nums text-slate-600">
                        {c.soft_score ?? "—"}
                      </td>
                      <td className="py-3 pr-4 text-xs tabular-nums">
                        {c.integrity_score === null ? (
                          "—"
                        ) : (
                          <span
                            className={
                              c.integrity_score >= 85
                                ? "text-emerald-700"
                                : c.integrity_score >= 70
                                  ? "text-amber-700"
                                  : "text-rose-700"
                            }
                          >
                            {c.integrity_score}
                          </span>
                        )}
                      </td>
                      <td className="py-3 pr-4">
                        <RecommendationBadge value={c.recommendation} />
                      </td>
                      <td className="py-3 pr-4 text-xs">
                        {c.final_decision ? (
                          <span className="font-medium text-slate-700">{c.final_decision}</span>
                        ) : (
                          <span className="text-slate-400">awaiting human</span>
                        )}
                      </td>
                      <td className="py-3 text-right">
                        <LinkButton href={`/interviews/${c.interview_id}`}>Open</LinkButton>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              </div>
              <Pagination
                className="mt-4"
                page={candPage}
                pages={candPages}
                total={candTotal}
                pageSize={CAND_PAGE_SIZE}
                onPageChange={setCandPage}
              />
            </>
          )}
        </Card>
      )}

      <Validity report={validity} />
      <AdverseImpact report={impact} />
    </div>
  );
}

function Validity({ report }: { report: ValidityReport | null }) {
  if (!report || report.sample_size === 0) {
    return (
      <Card>
        <h2 className="text-base font-semibold">Predictive validity</h2>
        <p className="mt-2 text-sm text-slate-500">
          Record outcomes on completed interviews to see how well scores predict performance.
        </p>
      </Card>
    );
  }
  const r = report.overall_correlation;
  const tone = r === null ? "text-slate-500" : r >= 0.3 ? "text-emerald-700" : "text-amber-700";
  return (
    <Card>
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold">Predictive validity</h2>
        <span className="text-xs text-slate-500">n={report.sample_size}</span>
      </div>
      <div className="mt-3 flex items-baseline gap-3">
        <span className={`text-3xl font-bold ${tone}`}>{r === null ? "—" : r.toFixed(2)}</span>
        <span className="text-sm text-slate-600">{report.interpretation}</span>
      </div>
    </Card>
  );
}

function AdverseImpact({ report }: { report: AdverseImpactReport | null }) {
  if (!report || report.sample_size === 0) {
    return (
      <Card>
        <h2 className="text-base font-semibold">Adverse-impact monitor</h2>
        <p className="mt-2 text-sm text-slate-500">No consented demographic data for this role yet.</p>
      </Card>
    );
  }
  return (
    <Card>
      <h2 className="text-base font-semibold">Adverse-impact monitor</h2>
      <p className="mt-1 text-xs text-slate-500">{report.rule} · n={report.sample_size}</p>
      <div className="mt-4 flex flex-wrap gap-2">
        {report.attributes.map((attr) => (
          <span
            key={attr.attribute}
            className={
              attr.has_adverse_impact
                ? "rounded-full bg-rose-100 px-3 py-1 text-xs font-semibold text-rose-800"
                : "rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-800"
            }
          >
            {attr.attribute}: {attr.has_adverse_impact ? "review" : "ok"}
          </span>
        ))}
      </div>
    </Card>
  );
}

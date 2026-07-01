"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { IconChevronLeft } from "@/components/icons/MeetIcons";
import { api, ApiError, getToken } from "@/lib/api";
import type { AuditEntry, IntegrityReport, Interview, Message } from "@/lib/types";
import { VideoInterviewRoom } from "@/components/VideoInterviewRoom";
import { meetUrlForInterview } from "@/lib/meet";
import {
  Button,
  Card,
  ErrorNote,
  RecommendationBadge,
  ScoreBar,
} from "@/components/ui";

export default function InterviewPageClient({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const interviewId = Number(id);
  const searchParams = useSearchParams();
  const autoSimulate = searchParams.get("simulate") === "1";

  const [interview, setInterview] = useState<Interview | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [simulating, setSimulating] = useState(false);
  const [isRecruiter, setIsRecruiter] = useState(false);
  const [linkCopied, setLinkCopied] = useState(false);

  async function reload() {
    const i = await api.getInterview(interviewId);
    setInterview(i);
    setMessages(i.messages);
    return i;
  }

  useEffect(() => {
    reload().catch((e) =>
      setError(e instanceof ApiError ? e.message : "Could not load interview."),
    );
    if (getToken()) api.me().then(() => setIsRecruiter(true)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interviewId]);

  async function copyMeetLink() {
    if (!interview?.meeting_link) return;
    try {
      await navigator.clipboard.writeText(meetUrlForInterview(interview));
      setLinkCopied(true);
      window.setTimeout(() => setLinkCopied(false), 2000);
    } catch {
      /* ignore */
    }
  }

  if (!interview) {
    return error ? <ErrorNote message={error} /> : <p className="text-slate-400">Loading…</p>;
  }

  const completed = interview.status === "completed";
  const needsConsent = !completed && !interview.consent_acknowledged;
  const live = !completed;

  if (live) {
    return (
      <div className="fixed inset-0 z-50 flex flex-col bg-[#202124] text-white">
        <header className="flex shrink-0 items-center justify-between gap-3 border-b border-[#3c4043] px-4 py-3">
          <div className="flex min-w-0 items-center gap-3">
            {isRecruiter && (
              <Link
                href={`/jobs/${interview.job_id}`}
                className="inline-flex items-center gap-1 text-sm text-[#8ab4f8] hover:underline"
              >
                <IconChevronLeft />
                Back
              </Link>
            )}
            <div className="min-w-0">
              <p className="truncate text-sm font-medium">Interview #{interview.id}</p>
              <p className="text-xs text-[#9aa0a6]">
                {needsConsent ? "Consent required" : "Live · AI screening"}
              </p>
            </div>
          </div>
          {interview.meeting_link && (
            <button
              type="button"
              onClick={() => void copyMeetLink()}
              className="shrink-0 rounded-full border border-[#5f6368] px-3 py-1.5 text-xs hover:bg-[#3c4043]"
            >
              {linkCopied ? "Copied!" : "Copy join link"}
            </button>
          )}
        </header>

        {error && (
          <div className="shrink-0 px-4 py-2">
            <ErrorNote message={error} />
          </div>
        )}

        <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
          {needsConsent ? (
            <div className="flex flex-1 items-center justify-center overflow-y-auto p-4">
              <ConsentGate
                interviewId={interviewId}
                onConsented={reload}
                simulating={simulating}
                dark
              />
            </div>
          ) : (
            <VideoInterviewRoom
              interview={interview}
              interviewId={interviewId}
              candidateName="You"
              simulating={simulating}
              autoStart={autoSimulate}
              onUpdate={(i, msgs) => {
                setInterview(i);
                setMessages(msgs);
              }}
              onError={setError}
              onSimulatingChange={setSimulating}
            />
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white">
      <header className="border-b border-slate-200 bg-white px-4 py-4">
        <Link href={isRecruiter ? `/jobs/${interview.job_id}` : "/"} className="inline-flex items-center gap-1 text-sm text-brand-600 hover:underline">
          <IconChevronLeft />
          Back
        </Link>
      </header>
      <div className="mx-auto max-w-3xl space-y-6 px-4 py-6">
      {error && <ErrorNote message={error} />}
      <Result interview={interview} isRecruiter={isRecruiter} onChange={() => reload().then(() => undefined)} />
      <PassportBox interviewId={interviewId} />
      {!isRecruiter && <AppealBox interviewId={interviewId} />}
      </div>
    </div>
  );
}

function IntegrityPanel({
  report,
  score,
}: {
  report: IntegrityReport;
  score: number | null;
}) {
  const tone =
    report.risk_level === "clean" || report.risk_level === "low"
      ? "border-emerald-200 bg-emerald-50 text-emerald-900"
      : report.risk_level === "medium"
        ? "border-amber-200 bg-amber-50 text-amber-900"
        : "border-rose-200 bg-rose-50 text-rose-900";

  return (
    <div className={`mt-4 rounded-lg border p-3 text-sm ${tone}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold">Integrity review</h3>
        {score !== null && (
          <span className="text-xs font-medium uppercase tracking-wide">
            {score}/100 · {report.risk_level} risk
          </span>
        )}
      </div>
      <p className="mt-1 text-xs opacity-90">{report.summary}</p>
      {report.video_proctoring && (
        <p className="mt-1 text-xs font-medium opacity-90">
          Includes video/screen proctoring signals from the mock call.
        </p>
      )}
      {report.flags.length > 0 && (
        <ul className="mt-3 space-y-2 text-xs">
          {report.flags.map((f) => (
            <li key={`${f.code}-${f.evidence}`} className="rounded-md bg-white/60 p-2">
              <span className="font-medium uppercase">{f.severity}</span>
              {" · "}
              {f.message}
              <div className="mt-0.5 opacity-75">{f.evidence}</div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function OutcomeForm({ interviewId }: { interviewId: number }) {
  const [hired, setHired] = useState(false);
  const [rating, setRating] = useState("");
  const [retained, setRetained] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    setError(null);
    try {
      await api.recordOutcome(interviewId, {
        hired,
        performance_rating: rating ? Number(rating) : null,
        retained_90d: retained,
        notes: null,
      });
      setSaved(true);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save outcome.");
    }
  }

  return (
    <div className="mt-4 rounded-lg border border-slate-200 p-3">
      <h4 className="text-sm font-semibold">Record hire outcome</h4>
      <p className="text-xs text-slate-500">Feeds the validity loop — proves the score predicts performance.</p>
      {error && <div className="mt-2"><ErrorNote message={error} /></div>}
      <div className="mt-2 flex flex-wrap items-center gap-3 text-sm">
        <label className="flex items-center gap-1">
          <input type="checkbox" checked={hired} onChange={(e) => setHired(e.target.checked)} /> Hired
        </label>
        <label className="flex items-center gap-1">
          <input type="checkbox" checked={retained} onChange={(e) => setRetained(e.target.checked)} /> Retained 90d
        </label>
        <input
          type="number"
          min={0}
          max={100}
          value={rating}
          onChange={(e) => setRating(e.target.value)}
          placeholder="90-day rating"
          className="input w-32"
          aria-label="Performance rating"
        />
        <Button onClick={save}>{saved ? "Saved ✓" : "Save outcome"}</Button>
      </div>
    </div>
  );
}

function PassportBox({ interviewId }: { interviewId: number }) {
  const [url, setUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function issue() {
    setBusy(true);
    setError(null);
    try {
      const p = await api.issuePassport(interviewId);
      setUrl(p.share_url);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not issue passport.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <h3 className="text-sm font-semibold">Interview Passport</h3>
      <p className="mt-1 text-xs text-slate-500">
        Issue a verified, portable score you can reuse with other employers (with your consent).
      </p>
      {error && <div className="mt-2"><ErrorNote message={error} /></div>}
      {url ? (
        <p className="mt-2 break-all text-sm">
          Your passport:{" "}
          <a className="text-brand-600 underline" href={url} target="_blank" rel="noreferrer">
            {url}
          </a>
        </p>
      ) : (
        <div className="mt-2">
          <Button onClick={issue} disabled={busy}>
            {busy ? "…" : "Get my passport"}
          </Button>
        </div>
      )}
    </Card>
  );
}

function ConsentGate({
  interviewId,
  onConsented,
  simulating,
  dark = false,
}: {
  interviewId: number;
  onConsented: () => Promise<Interview>;
  simulating: boolean;
  dark?: boolean;
}) {
  const [ai, setAi] = useState(false);
  const [data, setData] = useState(false);
  const [demo, setDemo] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function proceed() {
    setBusy(true);
    setError(null);
    try {
      await api.consent(interviewId);
      const attrs = Object.fromEntries(Object.entries(demo).filter(([, v]) => v));
      if (Object.keys(attrs).length > 0) {
        await api.submitDemographics(interviewId, attrs).catch(() => {});
      }
      await onConsented();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not record consent.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className={`max-w-lg ${dark ? "!border-[#5f6368] !bg-[#292a2d] !text-white" : ""}`}>
      <h2 className="text-base font-semibold">Before we start</h2>
      <p className={`mt-2 text-sm ${dark ? "text-[#9aa0a6]" : "text-slate-600"}`}>
        This is an <strong>AI video interview</strong> with <strong>Jordan</strong>, your virtual
        recruiter — Jordan uses a realistic voice and photoreal avatar (D-ID when configured, otherwise
        neural TTS). Your camera and microphone stay on; speech appears in the live transcript. A human
        reviewer makes the final hiring decision.
      </p>

      {error && <div className="mt-3"><ErrorNote message={error} /></div>}

      <div className="mt-4 space-y-2 text-sm">
        <label className="flex items-start gap-2">
          <input type="checkbox" checked={ai} onChange={(e) => setAi(e.target.checked)} className="mt-1" />
          <span>I understand this interview is conducted and scored by AI.</span>
        </label>
        <label className="flex items-start gap-2">
          <input type="checkbox" checked={data} onChange={(e) => setData(e.target.checked)} className="mt-1" />
          <span>I consent to my answers being processed for this application.</span>
        </label>
      </div>

      <details className="mt-4 text-sm">
        <summary className={`cursor-pointer font-medium ${dark ? "text-[#e8eaed]" : "text-slate-700"}`}>
          Optional: help us monitor fairness (private)
        </summary>
        <p className={`mt-2 text-xs ${dark ? "text-[#9aa0a6]" : "text-slate-500"}`}>
          Used only for aggregate bias monitoring. Never shown to the scorer. Entirely optional.
        </p>
        <div className="mt-2 grid grid-cols-3 gap-2">
          {(["gender", "ethnicity", "age_band"] as const).map((field) => (
            <input
              key={field}
              placeholder={field.replace("_", " ")}
              onChange={(e) => setDemo((d) => ({ ...d, [field]: e.target.value }))}
              className={`input ${dark ? "!border-[#5f6368] !bg-[#3c4043] !text-white" : ""}`}
              aria-label={field}
            />
          ))}
        </div>
      </details>

      <div className="mt-5">
        <button
          type="button"
          disabled={!ai || !data || busy || simulating}
          onClick={() => void proceed()}
          className="rounded-full bg-[#8ab4f8] px-6 py-2.5 text-sm font-semibold text-[#202124] disabled:opacity-40"
        >
          {busy ? "…" : "Join video interview"}
        </button>
      </div>
    </Card>
  );
}

function Result({
  interview,
  isRecruiter,
  onChange,
}: {
  interview: Interview;
  isRecruiter: boolean;
  onChange: () => Promise<void>;
}) {
  const [error, setError] = useState<string | null>(null);
  const [atsResult, setAtsResult] = useState<string | null>(null);

  async function exportAts() {
    setError(null);
    try {
      const res = await api.exportToAts(interview.id);
      setAtsResult(`${res.status} (${res.provider})`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not export to ATS.");
    }
  }

  async function openReport(format: "json" | "markdown") {
    try {
      const text = await api.fetchReport(interview.id, format);
      const blob = new Blob([text], {
        type: format === "json" ? "application/json" : "text/markdown",
      });
      window.open(URL.createObjectURL(blob), "_blank");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not open report.");
    }
  }

  async function decide(decision: string) {
    setError(null);
    try {
      await api.decision(interview.id, decision);
      await onChange();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not record decision.");
    }
  }

  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h2 className="text-base font-semibold">Result</h2>
          <RecommendationBadge value={interview.recommendation} />
          {interview.final_decision && (
            <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
              decision: {interview.final_decision}
            </span>
          )}
        </div>
        {isRecruiter && (
          <div className="flex gap-2">
            <Button variant="ghost" onClick={() => openReport("markdown")}>
              Report
            </Button>
            <Button variant="ghost" onClick={() => openReport("json")}>
              JSON
            </Button>
          </div>
        )}
      </div>

      {error && <div className="mt-3"><ErrorNote message={error} /></div>}

      {interview.overall_score !== null && (
        <div className="mt-3 space-y-3">
          <div>
            <p className="mb-1 text-xs font-medium uppercase text-slate-500">Overall</p>
            <ScoreBar score={interview.overall_score} />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {interview.technical_score !== null && (
              <div>
                <p className="mb-1 text-xs font-medium uppercase text-slate-500">Technical</p>
                <ScoreBar score={interview.technical_score} />
              </div>
            )}
            {interview.soft_score !== null && (
              <div>
                <p className="mb-1 text-xs font-medium uppercase text-slate-500">Soft skills</p>
                <ScoreBar score={interview.soft_score} />
              </div>
            )}
          </div>
        </div>
      )}
      {interview.summary && <p className="mt-3 text-sm text-slate-600">{interview.summary}</p>}

      {interview.integrity_report && (
        <IntegrityPanel report={interview.integrity_report} score={interview.integrity_score} />
      )}

      {interview.scheduled_at && (
        <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
          Next interview auto-scheduled for{" "}
          <strong>{new Date(interview.scheduled_at).toLocaleString()}</strong> ·{" "}
          <a className="underline" href={api.calendarIcsUrl(interview.id)}>
            add to calendar (.ics)
          </a>
        </div>
      )}

      <h3 className="mt-5 text-sm font-semibold">Scorecard</h3>
      <ul className="mt-2 space-y-3">
        {(interview.criteria_scores ?? []).map((c) => (
          <li key={c.name} className="text-sm">
            <div className="flex items-center justify-between">
              <span className="font-medium">
                {c.name}{" "}
                <span className="text-slate-400">
                  ×{c.weight}
                  {c.skill_type ? ` · ${c.skill_type}` : ""}
                </span>
              </span>
              <ScoreBar score={c.score} />
            </div>
            <p className="text-slate-500">{c.reasoning}</p>
          </li>
        ))}
      </ul>

      {isRecruiter ? (
        <div className="mt-5 border-t border-slate-200 pt-4">
          <h3 className="text-sm font-semibold">Human decision</h3>
          <p className="text-xs text-slate-500">The AI recommendation is only a suggestion.</p>
          <div className="mt-2 flex flex-wrap gap-2">
            <Button onClick={() => decide("advanced")}>Advance</Button>
            <Button variant="ghost" onClick={() => decide("on_hold")}>
              Hold
            </Button>
            <Button variant="ghost" onClick={() => decide("rejected")}>
              Reject
            </Button>
            <Button variant="ghost" onClick={exportAts}>
              Export to ATS
            </Button>
          </div>
          {atsResult && <p className="mt-2 text-xs text-slate-500">ATS: {atsResult}</p>}
          <OutcomeForm interviewId={interview.id} />
          <AuditTrail interviewId={interview.id} key={interview.decided_at ?? "audit"} />
        </div>
      ) : (
        <p className="mt-5 rounded-lg bg-slate-50 p-3 text-xs text-slate-500">
          A human reviewer will confirm this result before any decision is made.
        </p>
      )}
    </Card>
  );
}

function AuditTrail({ interviewId }: { interviewId: number }) {
  const [entries, setEntries] = useState<AuditEntry[] | null>(null);
  useEffect(() => {
    api.audit(interviewId).then(setEntries).catch(() => setEntries([]));
  }, [interviewId]);
  if (!entries || entries.length === 0) return null;
  return (
    <details className="mt-4 text-sm">
      <summary className="cursor-pointer font-medium text-slate-700">
        Audit trail ({entries.length})
      </summary>
      <ul className="mt-2 space-y-1 text-xs text-slate-500">
        {entries.map((e) => (
          <li key={e.id}>
            <span className="font-mono">{new Date(e.created_at).toLocaleString()}</span> ·{" "}
            <span className="font-medium text-slate-700">{e.action}</span> · {e.actor}
          </li>
        ))}
      </ul>
    </details>
  );
}

function AppealBox({ interviewId }: { interviewId: number }) {
  const [reason, setReason] = useState("");
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      await api.appeal(interviewId, reason.trim());
      setDone(true);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not submit appeal.");
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <Card>
        <p className="text-sm text-emerald-700">
          Your request for human review has been submitted. A recruiter will follow up.
        </p>
      </Card>
    );
  }

  return (
    <Card>
      <h3 className="text-sm font-semibold">Request a human review</h3>
      <p className="mt-1 text-xs text-slate-500">
        Disagree with the outcome, or had technical issues? Ask a person to review.
      </p>
      {error && <div className="mt-2"><ErrorNote message={error} /></div>}
      <textarea
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        rows={3}
        placeholder="Tell us why you'd like a review…"
        className="input mt-2 resize-none"
        aria-label="Appeal reason"
      />
      <div className="mt-2">
        <Button onClick={submit} disabled={busy || !reason.trim()}>
          {busy ? "…" : "Submit request"}
        </Button>
      </div>
    </Card>
  );
}

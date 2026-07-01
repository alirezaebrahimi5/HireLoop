"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError, type JobCreateInput } from "@/lib/api";
import type { JobSummary, JobTemplate, PipelineSummary, RubricCriterion } from "@/lib/types";
import { Button, Card, ErrorNote } from "@/components/ui";
import { Pagination } from "@/components/Pagination";
import { RequireAuth } from "@/components/RequireAuth";

const EMPTY_CRITERION: RubricCriterion = { name: "", weight: 2, question: "" };

export default function JobsPage() {
  return (
    <RequireAuth>
      <JobsDashboard />
    </RequireAuth>
  );
}

function JobsDashboard() {
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [jobsTotal, setJobsTotal] = useState(0);
  const [candidatesTotal, setCandidatesTotal] = useState(0);
  const [jobsPage, setJobsPage] = useState(1);
  const [jobsPages, setJobsPages] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const JOBS_PAGE_SIZE = 12;

  const [title, setTitle] = useState("");
  const [vertical, setVertical] = useState("support");
  const [threshold, setThreshold] = useState(65);
  const [rubric, setRubric] = useState<RubricCriterion[]>([
    { name: "Customer empathy", weight: 3, question: "Describe a time you turned around an upset customer." },
    { name: "Problem solving", weight: 2, question: "Walk through how you resolved a tricky issue." },
  ]);
  const [submitting, setSubmitting] = useState(false);
  const [pipeline, setPipeline] = useState<PipelineSummary | null>(null);
  const [templates, setTemplates] = useState<JobTemplate[]>([]);
  const [templateBusy, setTemplateBusy] = useState<string | null>(null);

  async function load(page = jobsPage) {
    try {
      const [res, pipe, tmpl] = await Promise.all([
        api.listJobs(page, JOBS_PAGE_SIZE),
        api.pipelineSummary().catch(() => null),
        api.jobTemplates().catch(() => []),
      ]);
      setJobs(res.items);
      setJobsTotal(res.total);
      setJobsPages(res.pages);
      setCandidatesTotal(res.total_candidates);
      setJobsPage(res.page);
      setPipeline(pipe);
      setTemplates(tmpl);
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not reach the API.");
      setJobs([]);
    }
  }

  useEffect(() => {
    void load(jobsPage);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobsPage]);

  function updateCriterion(i: number, patch: Partial<RubricCriterion>) {
    setRubric((r) => r.map((c, idx) => (idx === i ? { ...c, ...patch } : c)));
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    const payload: JobCreateInput = {
      title,
      description: "",
      vertical,
      threshold,
      rubric: rubric.filter((c) => c.name && c.question),
    };
    try {
      await api.createJob(payload);
      setTitle("");
      setRubric([{ ...EMPTY_CRITERION }]);
      setShowCreate(false);
      setJobsPage(1);
      await load(1);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Failed to create job.");
    } finally {
      setSubmitting(false);
    }
  }

  async function createFromTemplate(templateId: string) {
    setTemplateBusy(templateId);
    setError(null);
    try {
      await api.createJobFromTemplate(templateId);
      setJobsPage(1);
      await load(1);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Failed to create from template.");
    } finally {
      setTemplateBusy(null);
    }
  }

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Jobs</h1>
          <p className="mt-1 text-sm text-slate-600">
            Create roles — the AI agent invites, interviews, and scores candidates automatically.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowCreate((v) => !v)}
          className="btn-primary rounded-lg px-4 py-2 text-sm font-medium"
        >
          {showCreate ? "Close" : "+ New job"}
        </button>
      </section>

      <div className="grid gap-3 sm:grid-cols-3">
        <Stat label="Roles" value={jobsTotal || "—"} />
        <Stat label="Candidates" value={candidatesTotal || "—"} />
        <Stat
          label="Need your decision"
          value={pipeline?.needs_decision ?? "—"}
          hint={pipeline ? "See Pipeline" : undefined}
        />
      </div>

      {error && <ErrorNote message={error} />}

      {templates.length > 0 && (
        <Card>
          <h2 className="text-base font-semibold">Start from a template</h2>
          <p className="mt-1 text-sm text-slate-500">
            Pre-built rubrics for support, retail, warehouse, and engineering roles.
          </p>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {templates.map((t) => (
              <button
                key={t.id}
                type="button"
                disabled={templateBusy === t.id}
                onClick={() => void createFromTemplate(t.id)}
                className="rounded-xl border border-slate-200 bg-slate-50/50 p-4 text-left transition hover:border-brand-300 hover:bg-white"
              >
                <p className="font-medium text-slate-900">{t.title}</p>
                <p className="mt-1 line-clamp-2 text-xs text-slate-500">{t.description}</p>
                <p className="mt-2 text-xs text-slate-400">
                  {t.criteria_count} criteria · threshold {t.threshold}
                </p>
              </button>
            ))}
          </div>
        </Card>
      )}

      {showCreate && (
        <Card>
          <h2 className="text-base font-semibold">Create a new role</h2>
          <form className="mt-4 space-y-4" onSubmit={handleCreate}>
            <Field label="Title">
              <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Customer Support Specialist" className="input" />
            </Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Vertical">
                <input value={vertical} onChange={(e) => setVertical(e.target.value)} className="input" />
              </Field>
              <Field label="Advance threshold">
                <input type="number" min={0} max={100} value={threshold} onChange={(e) => setThreshold(Number(e.target.value))} className="input" />
              </Field>
            </div>
            <fieldset className="space-y-3">
              <legend className="text-sm font-medium text-slate-700">Rubric</legend>
              {rubric.map((c, i) => (
                <div key={i} className="rounded-xl border border-slate-200 bg-slate-50/50 p-3">
                  <div className="grid grid-cols-3 gap-2">
                    <input value={c.name} onChange={(e) => updateCriterion(i, { name: e.target.value })} placeholder="Criterion" className="input col-span-2" aria-label={`Criterion ${i + 1} name`} />
                    <input type="number" min={1} max={10} value={c.weight} onChange={(e) => updateCriterion(i, { weight: Number(e.target.value) })} className="input" aria-label={`Criterion ${i + 1} weight`} />
                  </div>
                  <input value={c.question} onChange={(e) => updateCriterion(i, { question: e.target.value })} placeholder="Interview question" className="input mt-2" aria-label={`Criterion ${i + 1} question`} />
                  {rubric.length > 1 && (
                    <button type="button" onClick={() => setRubric((r) => r.filter((_, idx) => idx !== i))} className="mt-2 text-xs text-rose-600 hover:underline">
                      Remove
                    </button>
                  )}
                </div>
              ))}
              <button type="button" onClick={() => setRubric((r) => [...r, { ...EMPTY_CRITERION }])} className="text-sm font-medium text-brand-600 hover:underline">
                + Add criterion
              </button>
            </fieldset>
            <Button type="submit" disabled={submitting}>{submitting ? "Creating…" : "Create job"}</Button>
          </form>
        </Card>
      )}

      <section>
        <h2 className="mb-3 text-sm font-semibold text-slate-700">Your roles</h2>
        {jobs.length === 0 ? (
          <Card>
            <p className="text-sm text-slate-500">No jobs yet. Create one above, or log in with the demo account.</p>
          </Card>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {jobs.map((j) => (
                <Link
                  key={j.id}
                  href={`/jobs/${j.id}`}
                  className="group focus-ring rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-brand-200 hover:shadow-md"
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-700">
                      <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
                        <rect x="2" y="7" width="20" height="14" rx="2" />
                        <path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2" />
                      </svg>
                    </span>
                    <span className="badge-muted">{j.vertical}</span>
                  </div>
                  <h3 className="mt-4 font-semibold text-slate-900 group-hover:text-brand-700">{j.title}</h3>
                  <div className="mt-3 flex items-center justify-between text-sm text-slate-500">
                    <span>{j.candidate_count} candidate{j.candidate_count === 1 ? "" : "s"}</span>
                    <span>Threshold {j.threshold}</span>
                  </div>
                </Link>
              ))}
            </div>
            <Pagination
              className="mt-6"
              page={jobsPage}
              pages={jobsPages}
              total={jobsTotal}
              pageSize={JOBS_PAGE_SIZE}
              onPageChange={setJobsPage}
            />
          </>
        )}
      </section>
    </div>
  );
}

function Stat({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white px-4 py-3">
      <p className="text-xs font-medium text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums">{value}</p>
      {hint && (
        <Link href="/pipeline" className="mt-0.5 block text-xs text-brand-600 hover:underline">
          {hint}
        </Link>
      )}
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium text-slate-700">{label}</span>
      {children}
    </label>
  );
}

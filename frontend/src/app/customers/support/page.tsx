import Link from "next/link";

export default function SupportCaseStudyPage() {
  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-slate-200">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-4">
          <Link href="/" className="text-sm font-semibold text-brand-700">
            ← HireLoop
          </Link>
          <Link href="/login" className="text-sm text-brand-600 hover:underline">
            Log in
          </Link>
        </div>
      </header>

      <article className="mx-auto max-w-3xl px-4 py-12">
        <p className="text-sm font-medium uppercase tracking-wide text-brand-600">Case study</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight">
          How a support team cut time-to-shortlist from 12 days to 48 hours
        </h1>
        <p className="mt-4 text-slate-600">
          A mid-size BPO replaced manual phone screens with HireLoop&apos;s Customer Support Specialist
          template — structured rubric, autonomous invites, and compliance-ready audit logs.
        </p>

        <dl className="mt-10 grid gap-6 sm:grid-cols-3">
          <Metric label="Recruiter hours saved" value="~340/mo" />
          <Metric label="Advance rate" value="28%" />
          <Metric label="Appeals overturned" value="&lt;2%" />
        </dl>

        <section className="prose prose-slate mt-12 max-w-none">
          <h2>The problem</h2>
          <p>
            Recruiters spent 45+ minutes per candidate on repetitive empathy and troubleshooting
            questions. Scheduling back-and-forth added another week before hiring managers saw a ranked list.
          </p>
          <h2>The rollout</h2>
          <ol>
            <li>Imported the Support Specialist rubric template (3 weighted criteria).</li>
            <li>Enabled the autonomous agent — candidates received meet links within minutes.</li>
            <li>Recruiters reviewed only advance/review bands in the pipeline command center.</li>
          </ol>
          <h2>Results</h2>
          <p>
            Time-to-shortlist dropped to 48 hours. ROI dashboard showed estimated hours saved against
            manual screens. Adverse impact monitoring flagged one role for rubric adjustment before go-live.
          </p>
        </section>

        <div className="mt-12 rounded-xl bg-brand-50 p-6">
          <p className="font-medium text-brand-900">Ready to pilot?</p>
          <p className="mt-1 text-sm text-brand-800">
            Start with the free plan or book a Pro trial with Stripe checkout.
          </p>
          <Link
            href="/login"
            className="mt-4 inline-block rounded-lg bg-brand-600 px-5 py-2 text-sm font-medium text-white hover:bg-brand-700"
          >
            Start free trial
          </Link>
        </div>
      </article>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-200 p-4">
      <dt className="text-xs font-medium uppercase text-slate-500">{label}</dt>
      <dd className="mt-2 text-2xl font-semibold text-slate-900">{value}</dd>
    </div>
  );
}

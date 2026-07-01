import Link from "next/link";
import { BrandLogo } from "@/components/BrandLogo";

const FEATURES = [
  {
    title: "Autonomous AI agent",
    body: "Emails the candidate, sends a Meet-style join link, runs the structured interview, scores against your rubric, schedules the next step, and notifies the recruiter — without manual handoffs.",
  },
  {
    title: "Google Meet–style join",
    body: "Candidates open a shareable link, preview camera, microphone, and screen share in the lobby, then join a live video room with speech-to-text answers.",
  },
  {
    title: "Weighted rubric scoring",
    body: "Every role has explicit criteria, weights, and interview questions. Scores include per-criterion reasoning recruiters can defend in audits.",
  },
  {
    title: "Human-in-the-loop decisions",
    body: "AI recommends advance, review, or reject — but recruiters always make the final call. Every override is logged in an append-only audit trail.",
  },
  {
    title: "Adverse impact monitoring",
    body: "Four-fifths rule analytics flag roles where selection rates may disproportionately affect protected groups — before offers go out.",
  },
  {
    title: "Validity loop",
    body: "Record hire/no-hire outcomes and measure correlation between AI scores and on-the-job success. Prove quality-of-hire over time.",
  },
  {
    title: "Interview Passport",
    body: "Issue portable, consent-based score verification candidates can share with future employers — reducing repeat screening friction.",
  },
  {
    title: "ATS & calendar integrations",
    body: "Connect Greenhouse, Lever, Google Calendar, or Microsoft Calendar. Push ranked candidates and schedule panels automatically.",
  },
];

const STEPS = [
  { n: "1", title: "Create a role", body: "Pick a vertical template (support, retail, warehouse, engineering) or build a custom rubric with advance threshold." },
  { n: "2", title: "Agent invites candidates", body: "Autonomous pipeline emails a join link, or recruiters start interviews manually from the job page." },
  { n: "3", title: "Live video screen", body: "Candidate joins with camera, mic, and optional screen share — same preview in lobby and interview room." },
  { n: "4", title: "Structured AI interview", body: "One rubric question at a time, voice or typed answers, proctor signals for integrity." },
  { n: "5", title: "Ranked pipeline", body: "Recruiters review scores, appeals, adverse impact flags, and ROI metrics in one command center." },
];

const VERTICALS = [
  { name: "Customer Support", roles: "Specialists, team leads", metric: "48h time-to-shortlist" },
  { name: "Retail", roles: "Floor associates, cashiers", metric: "High-volume seasonal hiring" },
  { name: "Warehouse", roles: "Pickers, forklift ops", metric: "Safety-first rubrics" },
  { name: "Engineering", roles: "Software engineers", metric: "Technical + collaboration criteria" },
];

const FAQ = [
  {
    q: "Do candidates know it's AI?",
    a: "Yes. Consent and AI disclosure are required before any question is asked. Full transcripts are available for review and appeal.",
  },
  {
    q: "Can we run without a cloud LLM?",
    a: "Yes. The default heuristic engine runs fully offline for demos and air-gapped pilots. Gemini or OpenAI are optional when you add an API key.",
  },
  {
    q: "How does screen sharing work?",
    a: "Candidates share their display from the Meet lobby or interview room — the preview tile matches the camera tile. Proctoring can record screen-share events for integrity review.",
  },
  {
    q: "Is this EEOC-compliant?",
    a: "HireLoop is built compliance-native: explainable scores, human review gates, adverse impact analytics, demographic capture (opt-in, isolated from scoring), and audit exports.",
  },
  {
    q: "What's included in the free plan?",
    a: "3 active jobs and 50 interviews per month — enough to pilot one high-volume role with real candidates.",
  },
];

export function LandingPage() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      <header className="sticky top-0 z-50 border-b border-slate-200/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4">
          <BrandLogo href="/" />
          <nav className="hidden items-center gap-6 text-sm text-slate-600 md:flex">
            <a href="#how-it-works" className="hover:text-brand-600">How it works</a>
            <a href="#features" className="hover:text-brand-600">Features</a>
            <a href="#compliance" className="hover:text-brand-600">Compliance</a>
            <a href="#pricing" className="hover:text-brand-600">Pricing</a>
            <a href="#faq" className="hover:text-brand-600">FAQ</a>
          </nav>
          <div className="flex shrink-0 gap-2">
            <Link href="/login" className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100">
              Log in
            </Link>
            <Link href="/login" className="btn-primary rounded-lg px-4 py-2 text-sm">
              Start free
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="border-b border-slate-100 bg-gradient-to-b from-brand-50/80 via-white to-white">
        <div className="mx-auto grid max-w-6xl gap-12 px-4 py-16 lg:grid-cols-2 lg:py-24">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-brand-600">
              Compliance-native AI hiring
            </p>
            <h1 className="mt-4 text-4xl font-bold leading-tight tracking-tight text-slate-900 sm:text-5xl">
              First-round screening that runs itself — and holds up in an audit.
            </h1>
            <p className="mt-6 text-lg leading-relaxed text-slate-600">
              HireLoop replaces repetitive phone screens with structured AI video interviews,
              transparent rubric scoring, autonomous scheduling, and a recruiter pipeline built
              for high-volume roles in support, retail, warehouse, and more.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/login" className="btn-primary rounded-xl px-6 py-3 text-base">
                Try live demo
              </Link>
              <Link href="/customers/support" className="btn-secondary rounded-xl px-6 py-3 text-base">
                Read support case study
              </Link>
            </div>
            <p className="mt-4 text-sm text-slate-500">
              Demo login: <span className="font-mono text-slate-700">demo@hireloop.example</span> /{" "}
              <span className="font-mono text-slate-700">demo12345</span> — 12 roles, ~400 mock interviews pre-loaded.
            </p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xl shadow-slate-200/50">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Recruiter pipeline snapshot</p>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <StatBox label="Interviews this month" value="847" />
              <StatBox label="Hours saved (est.)" value="634h" />
              <StatBox label="Advance rate" value="28%" />
              <StatBox label="Open appeals" value="3" />
            </div>
            <ul className="mt-6 space-y-2 text-sm text-slate-600">
              <li className="flex gap-2"><Check /> Autonomous agent sent 142 invites overnight</li>
              <li className="flex gap-2"><Check /> 38 candidates awaiting recruiter decision</li>
              <li className="flex gap-2"><Check /> 2 roles flagged for adverse impact review</li>
            </ul>
          </div>
        </div>
      </section>

      {/* Social proof */}
      <section className="border-b border-slate-100 py-10">
        <div className="mx-auto max-w-6xl px-4">
          <p className="text-center text-sm font-medium text-slate-500">
            Built for teams hiring 50–5,000 candidates per month
          </p>
          <div className="mt-6 flex flex-wrap items-center justify-center gap-x-12 gap-y-4 text-sm font-semibold text-slate-400">
            <span>Support BPOs</span>
            <span>Retail chains</span>
            <span>Logistics & warehouse</span>
            <span>Staffing agencies</span>
            <span>HR platforms</span>
          </div>
        </div>
      </section>

      {/* Problem */}
      <section className="py-20">
        <div className="mx-auto max-w-6xl px-4">
          <div className="mx-auto max-w-3xl text-center">
            <h2 className="text-3xl font-bold tracking-tight">Phone screens don&apos;t scale — and they don&apos;t defend you in court.</h2>
            <p className="mt-4 text-lg text-slate-600">
              Recruiters spend 45+ minutes per candidate asking the same questions. Scheduling adds days.
              Notes are inconsistent. When legal asks why someone was rejected, there&apos;s no structured record.
              HireLoop turns first-round screening into a repeatable, explainable, compliant product.
            </p>
          </div>
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            <ProblemCard
              title="Before HireLoop"
              items={[
                "Manual phone screens & calendar ping-pong",
                "Subjective notes in spreadsheets",
                "No validity data on what predicts success",
                "Compliance bolted on after the fact",
              ]}
              muted
            />
            <ProblemCard
              title="With HireLoop"
              items={[
                "Shareable Meet links + AI structured interview",
                "Weighted rubric scores with reasoning",
                "Outcome loop proves predictive validity",
                "Adverse impact + audit trail by design",
              ]}
            />
            <ProblemCard
              title="Typical results (pilots)"
              items={[
                "48h time-to-shortlist vs 12 days",
                "~45 min saved per completed screen",
                "<2% appeal overturn rate",
                "Recruiter focuses on advance/review only",
              ]}
            />
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="border-y border-slate-100 bg-slate-50 py-20">
        <div className="mx-auto max-w-6xl px-4">
          <h2 className="text-center text-3xl font-bold">How it works</h2>
          <p className="mx-auto mt-3 max-w-2xl text-center text-slate-600">
            From job creation to ranked shortlist — five steps, mostly automated.
          </p>
          <ol className="mt-12 space-y-6">
            {STEPS.map((s) => (
              <li key={s.n} className="flex gap-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-brand-600 text-sm font-bold text-white">
                  {s.n}
                </span>
                <div>
                  <h3 className="text-lg font-semibold">{s.title}</h3>
                  <p className="mt-1 text-slate-600">{s.body}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-20">
        <div className="mx-auto max-w-6xl px-4">
          <h2 className="text-3xl font-bold">Everything in one hiring loop</h2>
          <p className="mt-3 max-w-2xl text-lg text-slate-600">
            Not another generic &quot;AI HR&quot; tool — each module is engineered for defensible high-volume screening.
          </p>
          <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {FEATURES.map((f) => (
              <article key={f.title} className="rounded-xl border border-slate-200 p-5 hover:border-brand-200 hover:shadow-md">
                <h3 className="font-semibold text-brand-700">{f.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{f.body}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Video / Meet */}
      <section className="border-y border-slate-100 bg-brand-50/50 py-20">
        <div className="mx-auto grid max-w-6xl gap-12 px-4 lg:grid-cols-2">
          <div>
            <h2 className="text-3xl font-bold">Video interviews candidates actually understand</h2>
            <p className="mt-4 text-slate-600 leading-relaxed">
              No app install. Candidates click a link, see their camera and optional screen share in a
              Google Meet–style lobby, and join the AI interviewer. Speech recognition fills answers;
              proctoring captures tab focus and screen-share events for integrity review.
            </p>
            <ul className="mt-6 space-y-3 text-sm text-slate-700">
              <li className="flex gap-2"><Check /> Camera + microphone preview before join</li>
              <li className="flex gap-2"><Check /> Screen share tile — same size as camera feed</li>
              <li className="flex gap-2"><Check /> Live transcript with voice or typed answers</li>
              <li className="flex gap-2"><Check /> Daily.co embed when you configure production video</li>
            </ul>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex aspect-video items-center justify-center rounded-xl bg-slate-800 text-xs text-white">
              Camera preview
            </div>
            <div className="flex aspect-video items-center justify-center rounded-xl bg-slate-700 text-xs text-white">
              Screen share preview
            </div>
            <div className="col-span-2 flex aspect-video items-center justify-center rounded-xl border-2 border-dashed border-brand-300 bg-white text-sm text-brand-700">
              AI interviewer + live transcript
            </div>
          </div>
        </div>
      </section>

      {/* Compliance */}
      <section id="compliance" className="py-20">
        <div className="mx-auto max-w-6xl px-4">
          <h2 className="text-3xl font-bold">Compliance isn&apos;t a checkbox — it&apos;s the product</h2>
          <p className="mt-3 max-w-3xl text-lg text-slate-600">
            Regulators and candidates both ask the same question: was this fair and explainable?
            HireLoop gives you the artifacts before they ask.
          </p>
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[
              ["AI disclosure + consent gate", "Candidates must acknowledge AI and data use before answering."],
              ["Explainable scoring", "Every criterion includes weight, score, and natural-language reasoning."],
              ["Human final decision", "Recruiters override AI recommendations; overrides are audited."],
              ["Candidate appeals", "Open appeals workflow with recruiter resolution notes."],
              ["Adverse impact (4/5ths)", "Per-role selection rate monitoring by demographic bucket."],
              ["GDPR tools", "Org-wide JSON export and candidate erasure by email from Settings."],
            ].map(([title, body]) => (
              <div key={title} className="rounded-xl bg-slate-50 p-5">
                <h3 className="font-semibold">{title}</h3>
                <p className="mt-2 text-sm text-slate-600">{body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Verticals */}
      <section className="border-y border-slate-100 bg-slate-50 py-20">
        <div className="mx-auto max-w-6xl px-4">
          <h2 className="text-3xl font-bold">Vertical templates — go live in minutes</h2>
          <p className="mt-3 text-slate-600">
            Pre-built rubrics for the roles you hire most. One click from the Jobs page.
          </p>
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {VERTICALS.map((v) => (
              <div key={v.name} className="rounded-xl border border-slate-200 bg-white p-5">
                <h3 className="font-semibold text-brand-700">{v.name}</h3>
                <p className="mt-1 text-sm text-slate-500">{v.roles}</p>
                <p className="mt-3 text-xs font-medium text-emerald-700">{v.metric}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ROI */}
      <section className="py-20">
        <div className="mx-auto max-w-6xl px-4">
          <div className="rounded-2xl border border-brand-200 bg-gradient-to-br from-brand-50 to-white p-8 lg:p-12">
            <h2 className="text-2xl font-bold">ROI you can show your CFO</h2>
            <p className="mt-3 max-w-2xl text-slate-600">
              The Insights dashboard estimates recruiter hours saved vs manual phone screens, advance rates,
              and cost per completed interview — using your org&apos;s real completion data.
            </p>
            <div className="mt-8 grid gap-4 sm:grid-cols-3">
              <StatBox label="Baseline per screen" value="45 min" large />
              <StatBox label="Typical Pro plan" value="$99/mo" large />
              <StatBox label="Break-even" value="~22 screens" large />
            </div>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="border-t border-slate-100 bg-slate-50 py-20">
        <div className="mx-auto max-w-6xl px-4">
          <h2 className="text-center text-3xl font-bold">Simple pricing</h2>
          <p className="mt-3 text-center text-slate-600">Start free. Upgrade when volume grows. Stripe checkout in production.</p>
          <div className="mt-12 grid gap-6 lg:grid-cols-3">
            <PriceCard
              name="Free"
              price="$0"
              period="forever"
              detail="For pilots and evaluation"
              features={["3 active jobs", "50 interviews / month", "Full compliance suite", "Mock autonomous agent"]}
            />
            <PriceCard
              name="Pro"
              price="$99"
              period="/ month"
              detail="Growing recruiting teams"
              highlight
              features={["25 active jobs", "500 interviews / month", "Stripe billing", "Email invites (Resend)"]}
            />
            <PriceCard
              name="Enterprise"
              price="$499"
              period="/ month"
              detail="High-volume & compliance-heavy"
              features={["Unlimited jobs", "Unlimited interviews", "Daily.co video", "OAuth ATS + calendar"]}
            />
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="py-20">
        <div className="mx-auto max-w-3xl px-4">
          <h2 className="text-center text-3xl font-bold">Frequently asked questions</h2>
          <dl className="mt-10 space-y-6">
            {FAQ.map((item) => (
              <div key={item.q} className="border-b border-slate-200 pb-6">
                <dt className="font-semibold text-slate-900">{item.q}</dt>
                <dd className="mt-2 text-sm leading-relaxed text-slate-600">{item.a}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      {/* CTA */}
      <section className="border-t border-slate-200 bg-brand-600 py-16 text-white">
        <div className="mx-auto max-w-3xl px-4 text-center">
          <h2 className="text-3xl font-bold">Ready to replace phone screens?</h2>
          <p className="mt-4 text-brand-100">
            Log in with the demo account or create a free org — full pipeline, meet links, and analytics in under five minutes.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <Link href="/login" className="rounded-xl bg-white px-8 py-3 font-semibold text-brand-700 hover:bg-brand-50">
              Start free trial
            </Link>
            <Link href="/customers/support" className="rounded-xl border border-white/40 px-8 py-3 font-medium hover:bg-white/10">
              View case study
            </Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 py-10 text-center text-sm text-slate-500">
        <p>© {new Date().getFullYear()} HireLoop — validated, compliance-native AI hiring.</p>
        <p className="mt-2">
          <Link href="/login" className="text-brand-600 hover:underline">Recruiter app</Link>
          {" · "}
          <Link href="/customers/support" className="text-brand-600 hover:underline">Case study</Link>
        </p>
      </footer>
    </div>
  );
}

function Check() {
  return (
    <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-emerald-100 text-xs text-emerald-700">
      ✓
    </span>
  );
}

function StatBox({ label, value, large }: { label: string; value: string; large?: boolean }) {
  return (
    <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className={`mt-1 font-semibold tabular-nums text-slate-900 ${large ? "text-2xl" : "text-xl"}`}>{value}</p>
    </div>
  );
}

function ProblemCard({
  title,
  items,
  muted,
}: {
  title: string;
  items: string[];
  muted?: boolean;
}) {
  return (
    <div className={`rounded-2xl border p-6 ${muted ? "border-slate-200 bg-slate-50" : "border-brand-200 bg-brand-50/30"}`}>
      <h3 className="font-semibold">{title}</h3>
      <ul className="mt-4 space-y-2 text-sm text-slate-600">
        {items.map((item) => (
          <li key={item} className="flex gap-2">
            <span className="text-brand-600">•</span>
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}

function PriceCard({
  name,
  price,
  period,
  detail,
  features,
  highlight,
}: {
  name: string;
  price: string;
  period: string;
  detail: string;
  features: string[];
  highlight?: boolean;
}) {
  return (
    <div
      className={`flex flex-col rounded-2xl border p-6 ${
        highlight ? "border-brand-500 bg-white shadow-lg ring-2 ring-brand-500/20" : "border-slate-200 bg-white"
      }`}
    >
      {highlight && (
        <span className="mb-2 w-fit rounded-full bg-brand-600 px-2 py-0.5 text-xs font-medium text-white">
          Most popular
        </span>
      )}
      <h3 className="text-lg font-semibold">{name}</h3>
      <p className="text-sm text-slate-500">{detail}</p>
      <p className="mt-4">
        <span className="text-4xl font-bold">{price}</span>
        <span className="text-slate-500">{period}</span>
      </p>
      <ul className="mt-6 flex-1 space-y-2 text-sm text-slate-600">
        {features.map((f) => (
          <li key={f} className="flex gap-2">
            <Check />
            {f}
          </li>
        ))}
      </ul>
      <Link href="/login" className={`mt-8 block text-center rounded-xl py-2.5 text-sm font-medium ${highlight ? "btn-primary" : "btn-secondary"}`}>
        Get started
      </Link>
    </div>
  );
}

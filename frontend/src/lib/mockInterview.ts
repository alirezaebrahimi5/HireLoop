/** Generate realistic mock candidate answers for the heuristic scorer. */

const OPENERS = [
  "In my previous role I led a cross-functional initiative over three months",
  "Last quarter I owned this exact problem end to end",
  "I recently handled a high-stakes situation where stakeholders were misaligned",
];

const DETAILS = [
  "I mapped the root cause, set weekly checkpoints, and documented decisions in writing.",
  "I broke the work into measurable milestones and tracked progress in a shared dashboard.",
  "I paired with design and ops, ran two pilot cycles, and incorporated feedback quickly.",
];

const OUTCOMES = [
  "We improved the outcome by 40% and reduced repeat incidents by half.",
  "Customer satisfaction rose 18 points and handle time dropped 25%.",
  "Delivery landed two weeks early with zero production regressions.",
];

function keywords(text: string): string[] {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ")
    .split(/\s+/)
    .filter((w) => w.length > 3)
    .slice(0, 6);
}

export function mockCandidateAnswer(criterion: string | null, question?: string | null): string {
  const terms = [
    ...keywords(criterion ?? ""),
    ...keywords(question ?? ""),
  ].filter(Boolean);
  const unique = [...new Set(terms)];
  const opener = OPENERS[Math.floor(Math.random() * OPENERS.length)];
  const detail = DETAILS[Math.floor(Math.random() * DETAILS.length)];
  const outcome = OUTCOMES[Math.floor(Math.random() * OUTCOMES.length)];
  const extra = unique.length ? ` Key themes: ${unique.join(", ")}.` : "";
  return `${opener}. ${detail} ${outcome}${extra}`;
}

export function mockCandidateIdentity(jobTitle: string): { name: string; email: string } {
  const slug = jobTitle.toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 24);
  const n = Math.floor(Math.random() * 9000) + 1000;
  return {
    name: "Alex Demo",
    email: `alex.demo.${slug}.${n}@mock-candidate.example`,
  };
}

export function mockResume(jobTitle: string): string {
  const vertical = jobTitle.toLowerCase();
  if (vertical.includes("engineer") || vertical.includes("devops") || vertical.includes("security")) {
    return (
      "Senior engineer with 6 years building distributed systems in Python and Go. " +
      "Led API redesign serving 2M daily requests, improved reliability to 99.95%, " +
      "and mentored three junior engineers on code review and incident response."
    );
  }
  if (vertical.includes("support")) {
    return (
      "Customer support lead with 4 years in SaaS. Resolved 40+ escalations weekly, " +
      "maintained 95% CSAT, and coached agents on empathy and de-escalation techniques."
    );
  }
  return (
    `Experienced professional applying for ${jobTitle}. ` +
    "5+ years cross-functional delivery, stakeholder communication, and measurable outcomes " +
    "across multiple initiatives with data-driven decision making."
  );
}

export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

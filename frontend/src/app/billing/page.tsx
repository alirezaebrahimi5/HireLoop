"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { RequireAuth } from "@/components/RequireAuth";
import { api } from "@/lib/api";
import type { BillingUsage, Organization, Plan } from "@/lib/types";

export default function BillingPage() {
  return (
    <RequireAuth>
      <Suspense fallback={<p className="text-sm text-slate-500">Loading billing…</p>}>
        <BillingContent />
      </Suspense>
    </RequireAuth>
  );
}

function BillingContent() {
  const searchParams = useSearchParams();
  const [usage, setUsage] = useState<BillingUsage | null>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [org, setOrg] = useState<Organization | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    const upgraded = searchParams.get("upgraded");
    if (upgraded) setNotice(`Upgraded to ${upgraded} plan.`);
    if (searchParams.get("canceled")) setNotice("Checkout canceled.");
  }, [searchParams]);

  useEffect(() => {
    Promise.all([api.billingUsage(), api.billingPlans(), api.orgMe()])
      .then(([u, p, o]) => {
        setUsage(u);
        setPlans(p);
        setOrg(o);
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  async function upgrade(planCode: string) {
    setBusy(planCode);
    setError(null);
    try {
      const checkout = await api.checkout(planCode);
      if (checkout.mode === "mock") {
        const u = await api.billingUsage();
        setUsage(u);
        setNotice(`Upgraded to ${planCode} (mock checkout).`);
      } else {
        window.location.href = checkout.checkout_url;
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upgrade failed");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold">Billing</h1>
          {org && <p className="text-sm text-slate-500">Organization: {org.name}</p>}
          <p className="mt-1 text-sm text-slate-500">
            Stripe Checkout when configured; mock upgrade in dev.
          </p>
        </div>

        {notice && (
          <p className="rounded bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{notice}</p>
        )}
        {error && <p className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}

        {usage && (
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <h2 className="font-medium">Current plan: {usage.plan_name}</h2>
            <p className="mt-2 text-sm text-slate-600">
              Jobs: {usage.jobs_used} / {usage.jobs_limit} · Interviews this month:{" "}
              {usage.interviews_used_this_month} / {usage.interviews_limit}
            </p>
          </div>
        )}

        <div className="grid gap-4 md:grid-cols-3">
          {plans.map((plan) => (
            <div key={plan.code} className="rounded-lg border border-slate-200 bg-white p-4">
              <h3 className="font-semibold">{plan.name}</h3>
              <p className="mt-1 text-2xl font-bold">
                {plan.price_cents === 0 ? "Free" : `$${(plan.price_cents / 100).toFixed(0)}/mo`}
              </p>
              <ul className="mt-3 space-y-1 text-sm text-slate-600">
                {plan.features.map((f) => (
                  <li key={f}>• {f}</li>
                ))}
              </ul>
              {plan.code !== "free" && usage?.plan_code !== plan.code && (
                <button
                  className="btn-primary mt-4 w-full"
                  disabled={busy === plan.code}
                  onClick={() => upgrade(plan.code)}
                >
                  {busy === plan.code ? "Redirecting…" : `Upgrade to ${plan.name}`}
                </button>
              )}
              {usage?.plan_code === plan.code && (
                <p className="mt-4 text-sm font-medium text-brand-600">Current plan</p>
              )}
            </div>
          ))}
        </div>

        <Link href="/settings" className="text-sm text-brand-600 hover:underline">
          ← Back to settings
        </Link>
      </div>
  );
}

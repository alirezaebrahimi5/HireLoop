"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { RequireAuth } from "@/components/RequireAuth";
import { AiProviderSettings } from "@/components/AiProviderSettings";
import { api } from "@/lib/api";
import type { Organization } from "@/lib/types";

export default function SettingsPage() {
  const [org, setOrg] = useState<Organization | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [eraseEmail, setEraseEmail] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .orgMe()
      .then(setOrg)
      .catch((e: Error) => setError(e.message));
  }, []);

  async function exportData() {
    setBusy(true);
    setError(null);
    try {
      const json = await api.exportPrivacyData();
      const blob = new Blob([json], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "hireloop-export.json";
      a.click();
      URL.revokeObjectURL(url);
      setNotice("Data export downloaded.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Export failed");
    } finally {
      setBusy(false);
    }
  }

  async function eraseCandidate(e: React.FormEvent) {
    e.preventDefault();
    if (!eraseEmail.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const result = await api.eraseCandidate(eraseEmail.trim());
      setNotice(`Erased ${result.deleted} candidate record(s) for ${result.email}.`);
      setEraseEmail("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erasure failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <RequireAuth>
      <div className="space-y-6">
        <h1 className="text-2xl font-semibold">Settings</h1>
        {error && <p className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
        {notice && (
          <p className="rounded bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{notice}</p>
        )}

        {org && (
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <h2 className="font-medium">Organization</h2>
            <dl className="mt-3 space-y-2 text-sm">
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Name</dt>
                <dd>{org.name}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Slug</dt>
                <dd className="font-mono text-xs">{org.slug}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-slate-500">Your role</dt>
                <dd className="capitalize">{org.role}</dd>
              </div>
            </dl>
          </div>
        )}

        <AiProviderSettings />

        <div className="grid gap-3 sm:grid-cols-2">
          <Link
            href="/billing"
            className="rounded-lg border border-slate-200 bg-white p-4 hover:border-brand-300"
          >
            <h3 className="font-medium">Billing & plans</h3>
            <p className="mt-1 text-sm text-slate-500">Usage limits and Stripe checkout</p>
          </Link>
          <Link
            href="/integrations"
            className="rounded-lg border border-slate-200 bg-white p-4 hover:border-brand-300"
          >
            <h3 className="font-medium">Integrations</h3>
            <p className="mt-1 text-sm text-slate-500">Calendar and ATS connectors</p>
          </Link>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="font-medium">Privacy & GDPR</h2>
          <p className="mt-1 text-sm text-slate-500">
            Export org interview data or erase a candidate by email (right to erasure).
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <button type="button" className="btn-secondary" disabled={busy} onClick={() => void exportData()}>
              Download data export
            </button>
          </div>
          <form className="mt-4 flex flex-wrap items-end gap-2" onSubmit={eraseCandidate}>
            <label className="block flex-1 min-w-[200px]">
              <span className="mb-1 block text-sm text-slate-600">Candidate email to erase</span>
              <input
                type="email"
                value={eraseEmail}
                onChange={(e) => setEraseEmail(e.target.value)}
                className="input w-full"
                placeholder="candidate@example.com"
              />
            </label>
            <button type="submit" className="btn-primary" disabled={busy || !eraseEmail.trim()}>
              Erase candidate
            </button>
          </form>
        </div>
      </div>
    </RequireAuth>
  );
}

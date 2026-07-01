"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { RequireAuth } from "@/components/RequireAuth";
import { api } from "@/lib/api";
import type { IntegrationStatus } from "@/lib/types";

const LABELS: Record<string, string> = {
  google_calendar: "Google Calendar",
  microsoft_calendar: "Microsoft Calendar",
  greenhouse: "Greenhouse ATS",
  lever: "Lever ATS",
};

export default function IntegrationsPage() {
  return (
    <RequireAuth>
      <Suspense fallback={<p className="text-sm text-slate-500">Loading integrations…</p>}>
        <IntegrationsContent />
      </Suspense>
    </RequireAuth>
  );
}

function IntegrationsContent() {
  const searchParams = useSearchParams();
  const [items, setItems] = useState<IntegrationStatus[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function load() {
    setItems(await api.listIntegrations());
  }

  useEffect(() => {
    const connected = searchParams.get("connected");
    if (connected) setNotice(`${LABELS[connected] ?? connected} connected via OAuth.`);
    load().catch((e: Error) => setError(e.message));
  }, [searchParams]);

  async function connectOAuth(provider: string) {
    setBusy(provider);
    setError(null);
    try {
      const { authorize_url } = await api.oauthAuthorize(provider);
      window.location.href = authorize_url;
    } catch (e) {
      setError(e instanceof Error ? e.message : "OAuth failed");
      setBusy(null);
    }
  }

  async function connectMock(provider: string) {
    setBusy(provider);
    setError(null);
    try {
      await api.mockConnect(provider);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Connect failed");
    } finally {
      setBusy(null);
    }
  }

  async function disconnect(provider: string) {
    setBusy(provider);
    setError(null);
    try {
      await api.disconnectIntegration(provider);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Disconnect failed");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold">Integrations</h1>
          <p className="text-sm text-slate-500">
            Connect calendar and ATS providers. OAuth when credentials are set; mock connect in dev.
          </p>
        </div>

        {notice && (
          <p className="rounded bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{notice}</p>
        )}
        {error && <p className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}

        <div className="space-y-3">
          {items.map((item) => (
            <div
              key={item.provider}
              className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white p-4"
            >
              <div>
                <p className="font-medium">{LABELS[item.provider] ?? item.provider}</p>
                <p className="text-sm capitalize text-slate-500">{item.status}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                {item.status === "connected" ? (
                  <button
                    className="btn-secondary"
                    disabled={busy === item.provider}
                    onClick={() => disconnect(item.provider)}
                  >
                    Disconnect
                  </button>
                ) : (
                  <>
                    {item.oauth_available && (
                      <button
                        className="btn-primary"
                        disabled={busy === item.provider}
                        onClick={() => connectOAuth(item.provider)}
                      >
                        {busy === item.provider ? "Redirecting…" : "Connect with OAuth"}
                      </button>
                    )}
                    <button
                      className="btn-secondary"
                      disabled={busy === item.provider}
                      onClick={() => connectMock(item.provider)}
                    >
                      Mock connect
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>

        <Link href="/settings" className="text-sm text-brand-600 hover:underline">
          ← Back to settings
        </Link>
      </div>
  );
}

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { Appeal } from "@/lib/types";
import { RequireAuth } from "@/components/RequireAuth";
import { Button, Card, ErrorNote, LinkButton } from "@/components/ui";

export default function AppealsPage() {
  return (
    <RequireAuth>
      <Appeals />
    </RequireAuth>
  );
}

function Appeals() {
  const [appeals, setAppeals] = useState<Appeal[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notes, setNotes] = useState<Record<number, string>>({});

  async function load() {
    try {
      setAppeals(await api.listAppeals());
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load appeals.");
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function resolve(id: number) {
    const note = (notes[id] ?? "").trim();
    if (!note) return;
    try {
      await api.resolveAppeal(id, note);
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not resolve appeal.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold tracking-tight">Appeals</h1>
        <LinkButton href="/jobs">← Jobs</LinkButton>
      </div>

      {error && <ErrorNote message={error} />}

      {appeals.length === 0 ? (
        <p className="text-sm text-slate-500">No appeals submitted.</p>
      ) : (
        <div className="space-y-3">
          {appeals.map((a) => (
            <Card key={a.id}>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        a.status === "open"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {a.status}
                    </span>
                    <Link
                      href={`/interviews/${a.interview_id}`}
                      className="text-sm font-medium text-brand-600 hover:underline"
                    >
                      Interview #{a.interview_id}
                    </Link>
                  </div>
                  <p className="mt-2 text-sm text-slate-700">{a.reason}</p>
                  {a.resolution_note && (
                    <p className="mt-2 text-sm text-slate-500">
                      <span className="font-medium">Resolution:</span> {a.resolution_note}
                    </p>
                  )}
                </div>
                <span className="whitespace-nowrap text-xs text-slate-400">
                  {new Date(a.created_at).toLocaleDateString()}
                </span>
              </div>

              {a.status === "open" && (
                <div className="mt-3 flex gap-2">
                  <input
                    value={notes[a.id] ?? ""}
                    onChange={(e) => setNotes((n) => ({ ...n, [a.id]: e.target.value }))}
                    placeholder="Resolution note…"
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                    aria-label={`Resolution for appeal ${a.id}`}
                  />
                  <Button onClick={() => resolve(a.id)} disabled={!(notes[a.id] ?? "").trim()}>
                    Resolve
                  </Button>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

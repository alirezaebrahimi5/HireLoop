"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { AiSettings, AiSettingsUpdate, ProviderTestResult } from "@/lib/types";

type Draft = {
  ai_provider: string;
  recruiter_avatar: string;
  recruiter_tts_provider: string;
  gemini_api_key: string;
  gemini_model: string;
  openai_api_key: string;
  openai_model: string;
  elevenlabs_api_key: string;
  elevenlabs_voice_id: string;
  did_api_key: string;
  did_tts_voice: string;
};

const EMPTY_DRAFT: Draft = {
  ai_provider: "gemini",
  recruiter_avatar: "lipsync",
  recruiter_tts_provider: "auto",
  gemini_api_key: "",
  gemini_model: "",
  openai_api_key: "",
  openai_model: "",
  elevenlabs_api_key: "",
  elevenlabs_voice_id: "",
  did_api_key: "",
  did_tts_voice: "",
};

export function AiProviderSettings() {
  const [settings, setSettings] = useState<AiSettings | null>(null);
  const [draft, setDraft] = useState<Draft>(EMPTY_DRAFT);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [tests, setTests] = useState<Record<string, ProviderTestResult & { loading?: boolean }>>({});

  function hydrate(s: AiSettings) {
    setSettings(s);
    setDraft({
      ai_provider: s.ai_provider,
      recruiter_avatar: s.recruiter_avatar,
      recruiter_tts_provider: s.recruiter_tts_provider,
      gemini_api_key: "",
      gemini_model: s.gemini_model,
      openai_api_key: "",
      openai_model: s.openai_model,
      elevenlabs_api_key: "",
      elevenlabs_voice_id: s.elevenlabs_voice_id,
      did_api_key: "",
      did_tts_voice: s.did_tts_voice,
    });
  }

  useEffect(() => {
    api
      .getAiSettings()
      .then(hydrate)
      .catch((e: Error) => setError(e.message));
  }, []);

  function set<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((d) => ({ ...d, [key]: value }));
  }

  async function save() {
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      // Send selectors + models always; send keys only when the user typed one.
      const payload: AiSettingsUpdate = {
        ai_provider: draft.ai_provider,
        recruiter_avatar: draft.recruiter_avatar,
        recruiter_tts_provider: draft.recruiter_tts_provider,
        gemini_model: draft.gemini_model || undefined,
        openai_model: draft.openai_model || undefined,
        elevenlabs_voice_id: draft.elevenlabs_voice_id || undefined,
        did_tts_voice: draft.did_tts_voice || undefined,
      };
      if (draft.gemini_api_key.trim()) payload.gemini_api_key = draft.gemini_api_key.trim();
      if (draft.openai_api_key.trim()) payload.openai_api_key = draft.openai_api_key.trim();
      if (draft.elevenlabs_api_key.trim())
        payload.elevenlabs_api_key = draft.elevenlabs_api_key.trim();
      if (draft.did_api_key.trim()) payload.did_api_key = draft.did_api_key.trim();

      const updated = await api.updateAiSettings(payload);
      hydrate(updated);
      setNotice("Saved. New keys apply immediately — no restart needed.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save settings.");
    } finally {
      setSaving(false);
    }
  }

  async function runTest(provider: string) {
    setTests((t) => ({ ...t, [provider]: { provider, ok: false, detail: "", loading: true } }));
    try {
      const result = await api.testAiProvider(provider);
      setTests((t) => ({ ...t, [provider]: result }));
    } catch (e) {
      setTests((t) => ({
        ...t,
        [provider]: {
          provider,
          ok: false,
          detail: e instanceof Error ? e.message : "Test failed",
        },
      }));
    }
  }

  if (!settings) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-500">
        {error ? <span className="text-red-700">{error}</span> : "Loading AI settings…"}
      </div>
    );
  }

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <h2 className="font-medium">AI providers & API keys</h2>
      <p className="mt-1 text-sm text-slate-500">
        Set keys for each AI service and test them here. Saved keys apply immediately. Leave a key
        field blank to keep the current one.
      </p>

      {error && <p className="mt-3 rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      {notice && (
        <p className="mt-3 rounded bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{notice}</p>
      )}

      {/* Global selectors */}
      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        <Field label="Interview AI provider">
          <select
            className="input w-full"
            value={draft.ai_provider}
            onChange={(e) => set("ai_provider", e.target.value)}
          >
            <option value="heuristic">Heuristic (offline)</option>
            <option value="gemini">Gemini</option>
            <option value="openai">OpenAI</option>
          </select>
        </Field>
        <Field label="Recruiter avatar">
          <select
            className="input w-full"
            value={draft.recruiter_avatar}
            onChange={(e) => set("recruiter_avatar", e.target.value)}
          >
            <option value="lipsync">Lip-sync video (D-ID)</option>
            <option value="gemini">Photo + Gemini voice</option>
            <option value="static">Static photo</option>
            <option value="auto">Auto</option>
          </select>
        </Field>
        <Field label="Voice (TTS) provider">
          <select
            className="input w-full"
            value={draft.recruiter_tts_provider}
            onChange={(e) => set("recruiter_tts_provider", e.target.value)}
          >
            <option value="auto">Auto</option>
            <option value="gemini">Gemini</option>
            <option value="elevenlabs">ElevenLabs</option>
            <option value="openai">OpenAI</option>
            <option value="browser">Browser (robotic)</option>
          </select>
        </Field>
      </div>

      <div className="mt-5 space-y-5">
        <ProviderBlock
          title="Gemini"
          hint="Dialogue, scoring, speech-to-text, and (with billing) voice. Get a key at aistudio.google.com."
          keyStatus={settings.gemini_api_key.masked}
        >
          <Field label="API key">
            <input
              type="password"
              className="input w-full"
              placeholder={settings.gemini_api_key.set ? `Saved (${settings.gemini_api_key.masked})` : "Not set"}
              value={draft.gemini_api_key}
              onChange={(e) => set("gemini_api_key", e.target.value)}
            />
          </Field>
          <Field label="Model">
            <input
              className="input w-full"
              value={draft.gemini_model}
              onChange={(e) => set("gemini_model", e.target.value)}
              placeholder="gemini-2.5-flash"
            />
          </Field>
          <TestRow>
            <TestButton label="Test Gemini" onClick={() => runTest("gemini")} result={tests.gemini} />
            <TestButton
              label="Test Gemini voice"
              onClick={() => runTest("gemini_tts")}
              result={tests.gemini_tts}
            />
          </TestRow>
        </ProviderBlock>

        <ProviderBlock
          title="OpenAI"
          hint="Optional alternative for scoring and voice. Get a key at platform.openai.com."
          keyStatus={settings.openai_api_key.masked}
        >
          <Field label="API key">
            <input
              type="password"
              className="input w-full"
              placeholder={settings.openai_api_key.set ? `Saved (${settings.openai_api_key.masked})` : "Not set"}
              value={draft.openai_api_key}
              onChange={(e) => set("openai_api_key", e.target.value)}
            />
          </Field>
          <Field label="Model">
            <input
              className="input w-full"
              value={draft.openai_model}
              onChange={(e) => set("openai_model", e.target.value)}
              placeholder="gpt-4o-mini"
            />
          </Field>
          <TestRow>
            <TestButton label="Test OpenAI" onClick={() => runTest("openai")} result={tests.openai} />
          </TestRow>
        </ProviderBlock>

        <ProviderBlock
          title="ElevenLabs"
          hint="Natural recruiter voice (free tier available). Get a key at elevenlabs.io."
          keyStatus={settings.elevenlabs_api_key.masked}
        >
          <Field label="API key">
            <input
              type="password"
              className="input w-full"
              placeholder={
                settings.elevenlabs_api_key.set ? `Saved (${settings.elevenlabs_api_key.masked})` : "Not set"
              }
              value={draft.elevenlabs_api_key}
              onChange={(e) => set("elevenlabs_api_key", e.target.value)}
            />
          </Field>
          <Field label="Voice ID">
            <input
              className="input w-full"
              value={draft.elevenlabs_voice_id}
              onChange={(e) => set("elevenlabs_voice_id", e.target.value)}
              placeholder="21m00Tcm4TlvDq8ikWAM"
            />
          </Field>
          <TestRow>
            <TestButton
              label="Test ElevenLabs"
              onClick={() => runTest("elevenlabs")}
              result={tests.elevenlabs}
            />
          </TestRow>
        </ProviderBlock>

        <ProviderBlock
          title="D-ID (lip-sync video)"
          hint="Talking-head recruiter with its own voice. Use the REST key as email:password from studio.d-id.com."
          keyStatus={settings.did_api_key.masked}
        >
          <Field label="API key (email:password)">
            <input
              type="password"
              className="input w-full"
              placeholder={settings.did_api_key.set ? `Saved (${settings.did_api_key.masked})` : "Not set"}
              value={draft.did_api_key}
              onChange={(e) => set("did_api_key", e.target.value)}
            />
          </Field>
          <Field label="Voice (Microsoft Neural)">
            <input
              className="input w-full"
              value={draft.did_tts_voice}
              onChange={(e) => set("did_tts_voice", e.target.value)}
              placeholder="en-US-JennyNeural"
            />
          </Field>
          <TestRow>
            <TestButton label="Test D-ID" onClick={() => runTest("did")} result={tests.did} />
          </TestRow>
        </ProviderBlock>
      </div>

      <div className="mt-6 flex items-center gap-3">
        <button type="button" className="btn-primary" disabled={saving} onClick={() => void save()}>
          {saving ? "Saving…" : "Save AI settings"}
        </button>
        <span className="text-xs text-slate-400">Keys are stored on the server (same trust as env vars).</span>
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-medium uppercase tracking-wide text-slate-500">
        {label}
      </span>
      {children}
    </label>
  );
}

function ProviderBlock({
  title,
  hint,
  keyStatus,
  children,
}: {
  title: string;
  hint: string;
  keyStatus: string | null;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-slate-200 p-3">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">{title}</h3>
        <span
          className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
            keyStatus ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"
          }`}
        >
          {keyStatus ? "Key set" : "No key"}
        </span>
      </div>
      <p className="mt-1 text-xs text-slate-500">{hint}</p>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">{children}</div>
    </div>
  );
}

function TestRow({ children }: { children: React.ReactNode }) {
  return <div className="sm:col-span-2 flex flex-wrap items-center gap-2">{children}</div>;
}

function TestButton({
  label,
  onClick,
  result,
}: {
  label: string;
  onClick: () => void;
  result?: ProviderTestResult & { loading?: boolean };
}) {
  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        className="btn-secondary text-xs"
        disabled={result?.loading}
        onClick={onClick}
      >
        {result?.loading ? "Testing…" : label}
      </button>
      {result && !result.loading && (
        <span
          className={`text-xs ${result.ok ? "text-emerald-700" : "text-red-700"}`}
          title={result.detail}
        >
          {result.ok ? "✓" : "✗"} {result.detail}
        </span>
      )}
    </div>
  );
}

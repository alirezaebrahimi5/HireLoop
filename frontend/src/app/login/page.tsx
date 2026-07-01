"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { BrandLogo } from "@/components/BrandLogo";
import { IconChevronLeft } from "@/components/icons/MeetIcons";
import { api, ApiError, setTokens } from "@/lib/api";

const DEMO_EMAIL = "demo@hireloop.example";
const DEMO_PASSWORD = "demo12345";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res =
        mode === "login"
          ? await api.login(email.trim(), password)
          : await api.register(name.trim(), email.trim(), password);
      setTokens(res.access_token, res.refresh_token);
      router.push("/pipeline");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else if (err instanceof TypeError) {
        setError("Cannot reach the API. Start the backend on port 8000.");
      } else {
        setError("Something went wrong. Try again.");
      }
    } finally {
      setBusy(false);
    }
  }

  function useDemo() {
    setMode("login");
    setEmail(DEMO_EMAIL);
    setPassword(DEMO_PASSWORD);
    setError(null);
  }

  return (
    <div className="flex min-h-screen flex-col bg-white">
      <header className="flex items-center justify-between px-6 py-5 sm:px-8">
        <BrandLogo href="/" />
        <Link
          href="/"
          className="inline-flex items-center gap-1 text-sm text-slate-600 hover:text-slate-900"
        >
          <IconChevronLeft />
          Home
        </Link>
      </header>

      <main className="flex flex-1 flex-col items-center justify-center px-4 pb-12">
        <div className="w-full max-w-[400px]">
          <h1 className="text-2xl font-normal text-slate-900">
            {mode === "login" ? "Sign in" : "Create your account"}
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            {mode === "login"
              ? "Recruiter workspace. Candidates join interviews via link — no account needed."
              : "Start with a free org. No credit card required."}
          </p>

          {error && (
            <p role="alert" className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
              {error}
            </p>
          )}

          <form className="mt-8 space-y-5" onSubmit={submit}>
            {mode === "register" && (
              <Field label="Full name">
                <input
                  required
                  autoComplete="name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="auth-input"
                  placeholder="Alex Rivera"
                />
              </Field>
            )}
            <Field label="Email">
              <input
                required
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="auth-input"
                placeholder="you@company.com"
              />
            </Field>
            <Field label="Password">
              <input
                required
                type="password"
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                minLength={mode === "register" ? 8 : 1}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="auth-input"
                placeholder="Enter your password"
              />
            </Field>

            <button type="submit" disabled={busy} className="auth-btn-primary w-full">
              {busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
            </button>
          </form>

          <div className="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm">
            <button
              type="button"
              onClick={() => {
                setMode((m) => (m === "login" ? "register" : "login"));
                setError(null);
              }}
              className="font-medium text-brand-600 hover:text-brand-700"
            >
              {mode === "login" ? "Create account" : "Sign in instead"}
            </button>
            <button
              type="button"
              onClick={useDemo}
              className="text-slate-600 hover:text-slate-900"
            >
              Use demo account
            </button>
          </div>

          <p className="mt-8 border-t border-slate-200 pt-6 text-center text-xs leading-relaxed text-slate-500">
            Demo: {DEMO_EMAIL} · password {DEMO_PASSWORD}
            <br />
            Pre-loaded pipeline with mock interviews (offline AI).
          </p>
        </div>
      </main>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-medium text-slate-700">{label}</span>
      {children}
    </label>
  );
}

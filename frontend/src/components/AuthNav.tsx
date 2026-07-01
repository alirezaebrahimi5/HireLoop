"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, getToken, setToken } from "@/lib/api";

export function AuthNav() {
  const router = useRouter();
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) {
      setEmail(null);
      return;
    }
    api
      .me()
      .then((u) => setEmail(u.email))
      .catch(() => setEmail(null));
  }, []);

  async function logout() {
    try {
      await api.logout();
    } catch {
      /* clear local session even if API fails */
    }
    setToken(null);
    setEmail(null);
    router.push("/login");
  }

  if (!email) {
    return (
      <Link href="/login" className="focus-ring rounded text-sm font-medium text-brand-600">
        Recruiter login
      </Link>
    );
  }

  return (
    <div className="flex items-center gap-3 text-sm">
      <Link href="/analyze" className="focus-ring rounded text-slate-600 hover:text-slate-900">
        Analyze
      </Link>
      <Link href="/settings" className="focus-ring rounded text-slate-600 hover:text-slate-900">
        Settings
      </Link>
      <Link href="/appeals" className="focus-ring rounded text-slate-600 hover:text-slate-900">
        Appeals
      </Link>
      <span className="text-slate-400">{email}</span>
      <button
        onClick={logout}
        className="focus-ring rounded font-medium text-slate-600 hover:text-slate-900"
      >
        Log out
      </button>
    </div>
  );
}

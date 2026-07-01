"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, getToken, setToken } from "@/lib/api";

const LINKS = [
  { href: "/pipeline", label: "Pipeline" },
  { href: "/jobs", label: "Jobs" },
  { href: "/analyze", label: "Insights" },
  { href: "/settings", label: "Settings" },
] as const;

export function AppNav() {
  const pathname = usePathname();
  const router = useRouter();
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) {
      setEmail(null);
      return;
    }
    api.me().then((u) => setEmail(u.email)).catch(() => setEmail(null));
  }, [pathname]);

  async function logout() {
    try {
      await api.logout();
    } catch {
      /* ignore */
    }
    setToken(null);
    setEmail(null);
    router.push("/login");
  }

  if (!email) {
    return (
      <Link
        href="/login"
        className="focus-ring rounded-full px-4 py-2 text-sm font-medium text-brand-600 hover:bg-brand-50"
      >
        Sign in
      </Link>
    );
  }

  function active(href: string) {
    if (href === "/jobs") return pathname === "/jobs" || pathname.startsWith("/jobs/");
    return pathname.startsWith(href);
  }

  return (
    <nav className="flex items-center gap-1">
      {LINKS.map((item) => (
        <Link
          key={item.href}
          href={item.href}
          className={`focus-ring rounded-full px-3 py-1.5 text-sm transition ${
            active(item.href)
              ? "bg-slate-900 text-white"
              : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
          }`}
          aria-current={active(item.href) ? "page" : undefined}
        >
          {item.label}
        </Link>
      ))}
      <button
        type="button"
        onClick={logout}
        className="focus-ring ml-2 rounded-full px-3 py-1.5 text-sm text-slate-500 hover:bg-slate-100 hover:text-slate-800"
      >
        Sign out
      </button>
    </nav>
  );
}

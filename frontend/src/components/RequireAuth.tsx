"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, getToken, setToken } from "@/lib/api";

/** Gates recruiter-only pages. Redirects to /login when unauthenticated. */
export function RequireAuth({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [state, setState] = useState<"checking" | "ok">("checking");

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    api
      .me()
      .then(() => setState("ok"))
      .catch(() => {
        setToken(null);
        router.replace("/login");
      });
  }, [router]);

  if (state === "checking") {
    return <p className="text-sm text-slate-400">Checking access…</p>;
  }
  return <>{children}</>;
}

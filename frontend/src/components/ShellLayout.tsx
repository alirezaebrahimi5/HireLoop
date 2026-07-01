"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { AppNav } from "@/components/AppNav";
import { BrandLogo } from "@/components/BrandLogo";

export function ShellLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isMeet = pathname.startsWith("/meet");
  const isInterview = pathname.startsWith("/interviews");
  const isPublic =
    pathname === "/" ||
    pathname.startsWith("/customers") ||
    pathname.startsWith("/login") ||
    pathname.startsWith("/passport");

  if (isMeet || isInterview || isPublic) {
    return <>{children}</>;
  }

  return (
    <div className="min-h-screen bg-slate-50/50">
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <BrandLogo href="/pipeline" size="sm" />
          <AppNav />
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">{children}</main>
    </div>
  );
}

"use client";

export function Pagination({
  page,
  pages,
  total,
  pageSize,
  onPageChange,
  className = "",
}: {
  page: number;
  pages: number;
  total: number;
  pageSize: number;
  onPageChange: (page: number) => void;
  className?: string;
}) {
  if (pages <= 1) return null;

  const start = (page - 1) * pageSize + 1;
  const end = Math.min(page * pageSize, total);

  function go(next: number) {
    if (next >= 1 && next <= pages) onPageChange(next);
  }

  const window = buildWindow(page, pages);

  return (
    <div className={`flex flex-wrap items-center justify-between gap-3 ${className}`}>
      <p className="text-sm text-slate-500">
        Showing <span className="font-medium text-slate-700">{start}–{end}</span> of{" "}
        <span className="font-medium text-slate-700">{total}</span>
      </p>
      <nav className="flex items-center gap-1" aria-label="Pagination">
        <PageBtn disabled={page <= 1} onClick={() => go(page - 1)}>
          Prev
        </PageBtn>
        {window.map((p, i) =>
          p === "…" ? (
            <span key={`gap-${i}`} className="px-2 text-slate-400">
              …
            </span>
          ) : (
            <PageBtn key={p} active={p === page} onClick={() => go(p)}>
              {p}
            </PageBtn>
          ),
        )}
        <PageBtn disabled={page >= pages} onClick={() => go(page + 1)}>
          Next
        </PageBtn>
      </nav>
    </div>
  );
}

function PageBtn({
  children,
  onClick,
  disabled,
  active,
}: {
  children: React.ReactNode;
  onClick: () => void;
  disabled?: boolean;
  active?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`focus-ring min-w-[2.25rem] rounded-lg px-2.5 py-1.5 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-40 ${
        active
          ? "bg-brand-600 text-white"
          : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
      }`}
    >
      {children}
    </button>
  );
}

function buildWindow(page: number, pages: number): (number | "…")[] {
  if (pages <= 7) return Array.from({ length: pages }, (_, i) => i + 1);
  const out: (number | "…")[] = [1];
  if (page > 3) out.push("…");
  for (let p = Math.max(2, page - 1); p <= Math.min(pages - 1, page + 1); p += 1) {
    out.push(p);
  }
  if (page < pages - 2) out.push("…");
  out.push(pages);
  return out;
}

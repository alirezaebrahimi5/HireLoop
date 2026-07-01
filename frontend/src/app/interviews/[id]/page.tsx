import { Suspense } from "react";
import InterviewPageClient from "./InterviewPageClient";

export default function InterviewPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense fallback={<p className="text-slate-400">Loading interview…</p>}>
      <InterviewPageClient params={params} />
    </Suspense>
  );
}

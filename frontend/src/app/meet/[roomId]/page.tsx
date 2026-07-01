import { Suspense } from "react";
import MeetLobbyClient from "./MeetLobbyClient";

export default function MeetPage({ params }: { params: Promise<{ roomId: string }> }) {
  return (
    <Suspense fallback={<p className="text-slate-400">Loading meeting…</p>}>
      <MeetLobbyClient params={params} />
    </Suspense>
  );
}

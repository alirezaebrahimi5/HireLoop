import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Join interview — HireLoop",
};

export default function MeetLayout({ children }: { children: React.ReactNode }) {
  return <div className="min-h-screen bg-[#202124] text-white">{children}</div>;
}

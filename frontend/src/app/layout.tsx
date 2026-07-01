import type { Metadata } from "next";
import { ShellLayout } from "@/components/ShellLayout";
import "./globals.css";

export const metadata: Metadata = {
  title: "HireLoop — AI hiring loop",
  description: "Validated, compliance-native AI screening interviews.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <ShellLayout>{children}</ShellLayout>
      </body>
    </html>
  );
}

import { redirect } from "next/navigation";

/** Legacy URL — marketing home lives at `/`. */
export default function LandingRedirect() {
  redirect("/");
}

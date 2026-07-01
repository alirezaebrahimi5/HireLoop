import Link from "next/link";

type Props = {
  href?: string;
  dark?: boolean;
  size?: "sm" | "md";
};

export function BrandLogo({ href = "/", dark = false, size = "md" }: Props) {
  const box = size === "sm" ? "h-8 w-8 text-sm" : "h-9 w-9 text-base";
  const text = size === "sm" ? "text-base" : "text-lg";

  const inner = (
    <span className="inline-flex items-center gap-2.5">
      <span
        className={`flex ${box} items-center justify-center rounded-lg font-semibold ${
          dark ? "bg-[#8ab4f8] text-[#202124]" : "bg-brand-600 text-white"
        }`}
      >
        H
      </span>
      <span className={`${text} font-medium tracking-tight ${dark ? "text-white" : "text-slate-900"}`}>
        Hire<span className={dark ? "text-[#8ab4f8]" : "text-brand-600"}>Loop</span>
      </span>
    </span>
  );

  if (href) {
    return (
      <Link href={href} className="focus-ring inline-flex rounded-lg">
        {inner}
      </Link>
    );
  }
  return inner;
}

import { fileURLToPath } from "node:url";
import { dirname } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Slim, self-contained server output for Docker.
  output: "standalone",
  // Pin the tracing root to this app so a parent-dir lockfile doesn't confuse Next.
  outputFileTracingRoot: here,
};

export default nextConfig;

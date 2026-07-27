import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Bundles only what's needed to run the server into .next/standalone —
  // a much smaller, faster-to-build production image than copying the
  // full node_modules tree.
  output: "standalone",
};

export default nextConfig;

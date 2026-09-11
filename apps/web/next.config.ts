import type { NextConfig } from "next";
import path from "path";

const nextConfig: NextConfig = {
  output: "standalone",
  // Isolate from parent monorepo lockfile at repo root.
  outputFileTracingRoot: path.join(__dirname),
};

export default nextConfig;

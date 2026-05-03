import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Browser hits the dev server at 127.0.0.1:3000 / localhost:3000, but the container
  // binds 0.0.0.0. Next.js 16 blocks dev resources from "cross-origin" hosts by default,
  // which kills HMR + breaks client hydration on first load. Whitelist both.
  allowedDevOrigins: ["127.0.0.1", "localhost"],
};

export default nextConfig;

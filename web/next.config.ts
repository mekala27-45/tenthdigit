import type { NextConfig } from "next";

// A static export: every page is built from public/data at build time, so the site needs no server.
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
};

export default nextConfig;

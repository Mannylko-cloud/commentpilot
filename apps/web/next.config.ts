import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The cloud preview reaches the dev server through this hostname.
  allowedDevOrigins: [
    "pv-870c02e25d61-a37l-32fd2b5d-af2b-4c07-86b5-5ca21a267cf2.freebuff.site",
    "j9e0q8692n-3000.agent37.app",
    "localhost",
  ],
  // One container serves the dashboard and proxies to the FastAPI backend.
  output: "standalone",
  reactStrictMode: true,
  devIndicators: false,
};

export default nextConfig;

import type { NextConfig } from "next";

const backendUrl = process.env.BACKEND_URL;

const nextConfig: NextConfig = {
  output: "standalone",
  // In production Traefik routes /api/* straight to the backend; the rewrite is
  // only for `next dev` (and any setup where the browser can't reach the API
  // directly), pointing /api at the FastAPI server.
  async rewrites() {
    if (!backendUrl) return [];
    return [{ source: "/api/:path*", destination: `${backendUrl}/api/:path*` }];
  },
};

export default nextConfig;

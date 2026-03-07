import type { NextConfig } from "next";

const apiUrl = process.env.API_SERVER_URL || "http://localhost:5001";

const nextConfig: NextConfig = {
  allowedDevOrigins: ["*.replit.dev", "*.kirk.replit.dev"],
  async rewrites() {
    return [
      {
        source: "/api/health",
        destination: `${apiUrl}/api/health`,
      },
      {
        source: "/api/tickers/:path*",
        destination: `${apiUrl}/api/tickers/:path*`,
      },
      {
        source: "/api/research/:path*",
        destination: `${apiUrl}/api/research/:path*`,
      },
      {
        source: "/api/news/:path*",
        destination: `${apiUrl}/api/news/:path*`,
      },
      {
        source: "/api/picks/:path*",
        destination: `${apiUrl}/api/picks/:path*`,
      },
      {
        source: "/api/shariah/:path*",
        destination: `${apiUrl}/api/shariah/:path*`,
      },
      {
        source: "/api/paper-trading/:path*",
        destination: `${apiUrl}/api/paper-trading/:path*`,
      },
    ];
  },
};

export default nextConfig;

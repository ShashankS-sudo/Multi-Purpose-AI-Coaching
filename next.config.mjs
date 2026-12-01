/** @type {import('next').NextConfig} */
const BACKEND_ORIGIN =
  process.env.BACKEND_API_BASE || process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

const nextConfig = {
  /* config options here */
  experimental: {
    agentFeedback: true,
    proxyTimeout: 300_000,
  },
  cacheComponents: true,
  partialPrefetching: true,
  reactCompiler: true,
  async rewrites() {
    return {
      fallback: [
        {
          source: "/api/:path*",
          destination: `${BACKEND_ORIGIN}/api/:path*`,
        },
        {
          source: "/audio/:path*",
          destination: `${BACKEND_ORIGIN}/audio/:path*`,
        },
      ],
    };
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;

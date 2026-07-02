/** @type {import('next').NextConfig} */
const internalApi =
  (process.env.API_INTERNAL_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

const nextConfig = {
  // Rewrite /api/* to FastAPI. /api/chat/stream is served by the App Route handler
  // (src/app/api/chat/stream) which takes precedence over this rewrite at runtime.
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${internalApi}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;

import type { NextRequest } from "next/server";

export const runtime = "nodejs";

function internalApiBase(): string {
  const raw = process.env.API_INTERNAL_URL || "http://127.0.0.1:8000";
  return raw.replace(/\/$/, "");
}

/**
 * Proxies POST /api/chat/stream to FastAPI on the dev machine only.
 * Keeps SSE incremental (no buffering); browsers on other devices only use :3000.
 */
export async function POST(request: NextRequest) {
  const body = await request.text();

  let upstream: Response;
  try {
    upstream = await fetch(`${internalApiBase()}/api/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
      signal: request.signal,
    });
  } catch (e) {
    const message = e instanceof Error ? e.message : "Upstream fetch failed";
    return new Response(message, { status: 502 });
  }

  if (!upstream.ok) {
    const text = await upstream.text();
    return new Response(text, {
      status: upstream.status,
      headers: {
        "Content-Type":
          upstream.headers.get("content-type") || "text/plain; charset=utf-8",
      },
    });
  }

  if (!upstream.body) {
    return new Response("No response body from upstream", { status: 502 });
  }

  const headers = new Headers();
  const ct = upstream.headers.get("content-type");
  if (ct) headers.set("content-type", ct);
  const cacheControl = upstream.headers.get("cache-control");
  if (cacheControl) headers.set("cache-control", cacheControl);
  const noBuffer = upstream.headers.get("x-accel-buffering");
  if (noBuffer) headers.set("x-accel-buffering", noBuffer);
  headers.set("connection", "keep-alive");

  return new Response(upstream.body, {
    status: upstream.status,
    headers,
  });
}

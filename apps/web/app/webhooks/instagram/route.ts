import { NextResponse } from "next/server";

import { API_URL } from "@/lib/proxy";

export const dynamic = "force-dynamic";

/** Meta verification handshake. The API compares the verify token. */
export async function GET(request: Request) {
  const url = new URL(request.url);
  try {
    const response = await fetch(
      `${API_URL}/webhooks/instagram${url.search}`,
      { cache: "no-store" },
    );
    const text = await response.text();
    return new NextResponse(text, {
      status: response.status,
      headers: { "content-type": "text/plain; charset=utf-8" },
    });
  } catch (error) {
    console.error("webhook verify proxy failed:", error);
    return new NextResponse("backend unreachable", { status: 502 });
  }
}

/** Event delivery. The raw body must reach the API unchanged for the signature. */
export async function POST(request: Request) {
  const raw = await request.text();
  try {
    const response = await fetch(`${API_URL}/webhooks/instagram`, {
      method: "POST",
      headers: {
        "content-type": request.headers.get("content-type") ?? "application/json",
        "x-hub-signature-256": request.headers.get("x-hub-signature-256") ?? "",
      },
      body: raw,
      cache: "no-store",
    });
    const payload = await response.json().catch(() => ({}));
    return NextResponse.json(payload, { status: response.status });
  } catch (error) {
    console.error("webhook delivery proxy failed:", error);
    return NextResponse.json({ detail: "backend unreachable" }, { status: 502 });
  }
}

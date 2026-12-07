import { NextResponse } from "next/server";

const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

export async function PATCH(
  request: Request,
  context: { params: Promise<{ type: string }> },
) {
  const { type } = await context.params;
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "invalid JSON body" }, { status: 400 });
  }

  const cookie = request.headers.get("cookie");
  try {
    const response = await fetch(
      `${API_URL}/api/v1/automations/${encodeURIComponent(type)}`,
      {
        method: "PATCH",
        headers: {
          "content-type": "application/json",
          ...(cookie ? { cookie } : {}),
        },
        body: JSON.stringify(body),
        cache: "no-store",
      },
    );
    const payload = await response.json().catch(() => ({}));
    return NextResponse.json(payload, { status: response.status });
  } catch (error) {
    console.error("automation proxy failed:", error);
    return NextResponse.json(
      { detail: "Automation service unreachable" },
      { status: 502 },
    );
  }
}

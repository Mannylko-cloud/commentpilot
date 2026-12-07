import { NextResponse } from "next/server";

export const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

function withSessionCookie(
  apiResponse: Response,
  payload: unknown,
): NextResponse {
  const next = NextResponse.json(payload, { status: apiResponse.status });
  const setCookie = apiResponse.headers.get("set-cookie");
  if (setCookie) {
    // Pass the API's HttpOnly cookie through untouched.
    next.headers.append("set-cookie", setCookie);
  }
  return next;
}

/**
 * Proxy a JSON body to FastAPI, forwarding the browser's session cookie and
 * returning the API's Set-Cookie header to the browser. Same-origin only, so
 * no CORS is involved.
 */
export async function forwardJson(
  request: Request,
  path: string,
  method: "POST" | "PATCH" = "POST",
): Promise<NextResponse> {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "invalid JSON body" }, { status: 400 });
  }

  const cookie = request.headers.get("cookie");
  try {
    const response = await fetch(`${API_URL}${path}`, {
      method,
      headers: {
        "content-type": "application/json",
        ...(cookie ? { cookie } : {}),
      },
      body: JSON.stringify(body),
      cache: "no-store",
    });
    const payload = await response.json().catch(() => ({}));
    return withSessionCookie(response, payload);
  } catch (error) {
    console.error(`API ${path} failed:`, error);
    return NextResponse.json(
      { detail: "Backend service unreachable" },
      { status: 502 },
    );
  }
}

/** Proxy a bodiless POST (logout) and clear the cookie even on failure. */
export async function forwardEmptyPost(
  request: Request,
  path: string,
): Promise<NextResponse> {
  const cookie = request.headers.get("cookie");
  try {
    const response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: cookie ? { cookie } : undefined,
      cache: "no-store",
    });
    const payload = await response.json().catch(() => ({}));
    const next = withSessionCookie(response, payload);
    next.cookies.set("djmanny_session", "", { path: "/", maxAge: 0 });
    return next;
  } catch (error) {
    console.error(`API ${path} failed:`, error);
    const next = NextResponse.json(
      { detail: "Backend service unreachable" },
      { status: 502 },
    );
    next.cookies.set("djmanny_session", "", { path: "/", maxAge: 0 });
    return next;
  }
}

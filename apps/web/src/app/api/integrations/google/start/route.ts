import { NextResponse } from "next/server";

import { apiFetch } from "@/lib/api/server";
import { setAuthCookies } from "@/lib/auth/session";

const RETURN_COOKIE = "eventlens_google_return";

function safeReturnPath(raw: unknown): string {
  if (typeof raw !== "string") return "/dashboard";
  const path = raw.trim();
  if (!path.startsWith("/") || path.startsWith("//")) return "/dashboard";
  return path;
}

export async function POST(request: Request) {
  const body = await request.json().catch(() => ({}));
  const returnTo = safeReturnPath(
    typeof body === "object" && body && "return_to" in body
      ? (body as { return_to?: string }).return_to
      : "/dashboard",
  );
  const payload =
    typeof body === "object" && body
      ? { ...body, return_to: returnTo }
      : { return_to: returnTo };

  const { response, tokens } = await apiFetch("/integrations/google/authorize", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json().catch(() => ({}));
  const next = NextResponse.json(data, { status: response.status });
  if (tokens) setAuthCookies(next, tokens);
  if (response.ok) {
    next.cookies.set(RETURN_COOKIE, returnTo, {
      httpOnly: true,
      sameSite: "lax",
      secure:
        process.env.COOKIE_SECURE === "true" ||
        process.env.NODE_ENV === "production",
      path: "/",
      maxAge: 600,
    });
  }
  return next;
}

/** Optional GET for link-style connect: ?return_to=/dashboard/... */
export async function GET(request: Request) {
  const returnTo = safeReturnPath(
    new URL(request.url).searchParams.get("return_to") || "/dashboard",
  );
  const { response, tokens } = await apiFetch("/integrations/google/authorize", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ return_to: returnTo }),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    return NextResponse.json(data, { status: response.status });
  }
  const authorizeUrl =
    typeof data?.authorize_url === "string" ? data.authorize_url : null;
  if (!authorizeUrl) {
    return NextResponse.json(
      { error: { message: "Could not start Google sign-in." } },
      { status: 502 },
    );
  }
  const redirect = NextResponse.redirect(authorizeUrl);
  if (tokens) setAuthCookies(redirect, tokens);
  redirect.cookies.set(RETURN_COOKIE, returnTo, {
    httpOnly: true,
    sameSite: "lax",
    secure:
      process.env.COOKIE_SECURE === "true" || process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 600,
  });
  return redirect;
}

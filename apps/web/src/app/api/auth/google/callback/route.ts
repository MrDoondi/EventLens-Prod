import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { setAuthCookies } from "@/lib/auth/session";
import { safeNextPath } from "@/lib/auth/safe-next";
import { getApiUrl } from "@/lib/config";

const RETURN_COOKIE = "eventlens_google_auth_return";
const PENDING_COOKIE = "eventlens_google_auth_pending";

function appOrigin(): string {
  return (process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000").replace(/\/$/, "");
}

function finishRedirect(path: string, query: Record<string, string>) {
  const url = new URL(path, appOrigin());
  for (const [key, value] of Object.entries(query)) {
    url.searchParams.set(key, value);
  }
  const response = NextResponse.redirect(url);
  response.cookies.set(RETURN_COOKIE, "", { path: "/", maxAge: 0 });
  return response;
}

/**
 * Google redirects here with ?code=&state= for studio login.
 */
export async function GET(request: Request) {
  const url = new URL(request.url);
  const code = url.searchParams.get("code");
  const state = url.searchParams.get("state");
  const oauthError = url.searchParams.get("error");
  const cookieStore = await cookies();
  const returnTo = safeNextPath(cookieStore.get(RETURN_COOKIE)?.value);

  if (oauthError) {
    return finishRedirect("/login", { google: "denied" });
  }
  if (!code || !state) {
    return finishRedirect("/login", { google: "missing" });
  }

  const upstream = await fetch(`${getApiUrl()}/auth/google/callback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, state }),
    cache: "no-store",
  });
  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    const reason =
      typeof data?.error?.code === "string"
        ? data.error.code
        : typeof data?.error?.message === "string"
          ? data.error.message.slice(0, 80)
          : "error";
    return finishRedirect("/login", { google: "error", reason });
  }

  if (data?.status === "needs_studio" && typeof data?.pending_token === "string") {
    const response = NextResponse.redirect(new URL("/register/google", appOrigin()));
    response.cookies.set(RETURN_COOKIE, "", { path: "/", maxAge: 0 });
    response.cookies.set(PENDING_COOKIE, data.pending_token, {
      httpOnly: true,
      sameSite: "lax",
      secure:
        process.env.COOKIE_SECURE === "true" || process.env.NODE_ENV === "production",
      path: "/",
      maxAge: 600,
    });
    return response;
  }

  if (typeof data?.access_token !== "string" || typeof data?.refresh_token !== "string") {
    return finishRedirect("/login", { google: "error", reason: "no_tokens" });
  }

  const response = NextResponse.redirect(new URL(returnTo, appOrigin()));
  setAuthCookies(response, data);
  response.cookies.set(RETURN_COOKIE, "", { path: "/", maxAge: 0 });
  response.cookies.set(PENDING_COOKIE, "", { path: "/", maxAge: 0 });
  return response;
}

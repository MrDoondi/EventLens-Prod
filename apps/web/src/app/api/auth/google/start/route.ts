import { NextResponse } from "next/server";

import { getApiUrl } from "@/lib/config";
import { safeNextPath } from "@/lib/auth/safe-next";

const RETURN_COOKIE = "eventlens_google_auth_return";

function appOrigin(): string {
  return (process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000").replace(/\/$/, "");
}

/**
 * Start Google studio OAuth: store return path, get authorize URL, redirect.
 */
export async function GET(request: Request) {
  const url = new URL(request.url);
  const returnTo = safeNextPath(url.searchParams.get("return_to"));

  const upstream = await fetch(`${getApiUrl()}/auth/google/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ return_to: returnTo }),
    cache: "no-store",
  });
  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok || typeof data?.authorize_url !== "string") {
    const login = new URL("/login", appOrigin());
    login.searchParams.set("google", "error");
    const reason =
      typeof data?.error?.code === "string"
        ? data.error.code
        : typeof data?.error?.message === "string"
          ? data.error.message.slice(0, 80)
          : "start_failed";
    login.searchParams.set("reason", reason);
    return NextResponse.redirect(login);
  }

  const response = NextResponse.redirect(data.authorize_url);
  response.cookies.set(RETURN_COOKIE, returnTo, {
    httpOnly: true,
    sameSite: "lax",
    secure:
      process.env.COOKIE_SECURE === "true" || process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 600,
  });
  return response;
}

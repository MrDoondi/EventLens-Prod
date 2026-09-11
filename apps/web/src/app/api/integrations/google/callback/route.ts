import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { getApiUrl } from "@/lib/config";

const RETURN_COOKIE = "eventlens_google_return";

function appOrigin(): string {
  return (process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000").replace(/\/$/, "");
}

function safeReturnPath(raw: string | undefined): string {
  if (!raw) return "/dashboard";
  const path = raw.trim();
  if (!path.startsWith("/") || path.startsWith("//")) return "/dashboard";
  return path;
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
 * Google redirects here with ?code=&state=.
 * Exchange via API (state carries account identity), then send user back to studio.
 */
export async function GET(request: Request) {
  const url = new URL(request.url);
  const code = url.searchParams.get("code");
  const state = url.searchParams.get("state");
  const oauthError = url.searchParams.get("error");
  const cookieStore = await cookies();
  const returnTo = safeReturnPath(cookieStore.get(RETURN_COOKIE)?.value);

  if (oauthError) {
    return finishRedirect(returnTo, { google: "denied" });
  }
  if (!code || !state) {
    return finishRedirect(returnTo, { google: "missing" });
  }

  const upstream = await fetch(`${getApiUrl()}/integrations/google/callback`, {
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
    return finishRedirect(returnTo, { google: "error", reason });
  }

  // Prefer cookie return path (same browser that started OAuth).
  // Fall back to API redirect_url path if cookie missing.
  let path = returnTo;
  if (typeof data?.redirect_url === "string") {
    try {
      const parsed = new URL(data.redirect_url);
      if (parsed.origin === appOrigin() || parsed.hostname === "localhost") {
        path = safeReturnPath(parsed.pathname + parsed.search);
      }
    } catch {
      // keep cookie path
    }
  }
  return finishRedirect(path || returnTo, { google: "connected" });
}

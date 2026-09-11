import { NextResponse } from "next/server";

import {
  clearAuthCookies,
  getAccessToken,
  getRefreshToken,
  setAuthCookies,
  type AuthTokens,
} from "@/lib/auth/session";
import { getApiUrl } from "@/lib/config";

type ProxyResult = {
  response: Response;
  tokens: AuthTokens | null;
};

async function refreshTokens(refreshToken: string): Promise<AuthTokens | null> {
  const refreshed = await fetch(`${getApiUrl()}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  if (!refreshed.ok) return null;
  return (await refreshed.json()) as AuthTokens;
}

export async function apiFetch(
  path: string,
  init: RequestInit = {},
): Promise<ProxyResult> {
  const headers = new Headers(init.headers);
  let accessToken = await getAccessToken();
  let tokens: AuthTokens | null = null;

  if (!accessToken) {
    const refreshToken = await getRefreshToken();
    if (!refreshToken) {
      return {
        response: new Response(JSON.stringify({ error: { message: "Unauthorized" } }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        }),
        tokens: null,
      };
    }
    tokens = await refreshTokens(refreshToken);
    if (!tokens) {
      return {
        response: new Response(JSON.stringify({ error: { message: "Unauthorized" } }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        }),
        tokens: null,
      };
    }
    accessToken = tokens.access_token;
  }

  headers.set("Authorization", `Bearer ${accessToken}`);
  let response = await fetch(`${getApiUrl()}${path}`, { ...init, headers, cache: "no-store" });

  if (response.status === 401) {
    const refreshToken = tokens?.refresh_token || (await getRefreshToken());
    if (!refreshToken) {
      return { response, tokens: null };
    }
    tokens = await refreshTokens(refreshToken);
    if (!tokens) {
      return { response, tokens: null };
    }
    headers.set("Authorization", `Bearer ${tokens.access_token}`);
    response = await fetch(`${getApiUrl()}${path}`, { ...init, headers, cache: "no-store" });
  }

  return { response, tokens };
}

export async function jsonProxy(path: string, init: RequestInit = {}) {
  const { response, tokens } = await apiFetch(path, init);
  const data = await response.json().catch(() => ({}));
  const next = NextResponse.json(data, { status: response.status });
  if (tokens) setAuthCookies(next, tokens);
  if (response.status === 401) clearAuthCookies(next);
  return next;
}

export async function emptyProxy(path: string, init: RequestInit = {}) {
  const { response, tokens } = await apiFetch(path, init);
  const next = new NextResponse(null, { status: response.status });
  if (tokens) setAuthCookies(next, tokens);
  if (response.status === 401) clearAuthCookies(next);
  return next;
}

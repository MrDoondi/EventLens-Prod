import { NextResponse } from "next/server";

import {
  clearAuthCookies,
  getAccessToken,
  getRefreshToken,
  setAuthCookies,
} from "@/lib/auth/session";
import { getApiUrl } from "@/lib/config";

async function fetchMe(accessToken: string) {
  return fetch(`${getApiUrl()}/auth/me`, {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: "no-store",
  });
}

export async function GET() {
  let accessToken = await getAccessToken();
  if (!accessToken) {
    const refreshToken = await getRefreshToken();
    if (!refreshToken) {
      return NextResponse.json({ error: { message: "Unauthorized" } }, { status: 401 });
    }
    const refreshed = await fetch(`${getApiUrl()}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    const data = await refreshed.json().catch(() => ({}));
    if (!refreshed.ok) {
      const response = NextResponse.json(data, { status: 401 });
      clearAuthCookies(response);
      return response;
    }
    accessToken = data.access_token as string;
    const me = await fetchMe(accessToken);
    const meBody = await me.json().catch(() => ({}));
    const response = NextResponse.json(meBody, { status: me.status });
    setAuthCookies(response, data);
    return response;
  }

  const me = await fetchMe(accessToken);
  if (me.status !== 401) {
    const meBody = await me.json().catch(() => ({}));
    return NextResponse.json(meBody, { status: me.status });
  }

  const refreshToken = await getRefreshToken();
  if (!refreshToken) {
    const response = NextResponse.json({ error: { message: "Unauthorized" } }, { status: 401 });
    clearAuthCookies(response);
    return response;
  }
  const refreshed = await fetch(`${getApiUrl()}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  const data = await refreshed.json().catch(() => ({}));
  if (!refreshed.ok) {
    const response = NextResponse.json(data, { status: 401 });
    clearAuthCookies(response);
    return response;
  }
  const meRetry = await fetchMe(data.access_token as string);
  const meBody = await meRetry.json().catch(() => ({}));
  const response = NextResponse.json(meBody, { status: meRetry.status });
  setAuthCookies(response, data);
  return response;
}

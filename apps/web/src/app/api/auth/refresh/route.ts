import { NextResponse } from "next/server";

import { clearAuthCookies, getRefreshToken, setAuthCookies } from "@/lib/auth/session";
import { getApiUrl } from "@/lib/config";

export async function POST() {
  const refreshToken = await getRefreshToken();
  if (!refreshToken) {
    return NextResponse.json({ error: { message: "No refresh token" } }, { status: 401 });
  }
  const upstream = await fetch(`${getApiUrl()}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    const response = NextResponse.json(data, { status: upstream.status });
    clearAuthCookies(response);
    return response;
  }
  const response = NextResponse.json(data);
  setAuthCookies(response, data);
  return response;
}

import { NextResponse } from "next/server";

import { clearAuthCookies, getRefreshToken } from "@/lib/auth/session";
import { getApiUrl } from "@/lib/config";

export async function POST() {
  const refreshToken = await getRefreshToken();
  if (refreshToken) {
    await fetch(`${getApiUrl()}/auth/logout`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  }
  const response = NextResponse.json({ ok: true });
  clearAuthCookies(response);
  return response;
}

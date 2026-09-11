import { NextResponse } from "next/server";

import { apiFetch } from "@/lib/api/server";
import { clearAuthCookies, setAuthCookies } from "@/lib/auth/session";

export async function GET() {
  const { response, tokens } = await apiFetch("/organizations/me");
  const data = await response.json().catch(() => ({}));
  const next = NextResponse.json(data, { status: response.status });
  if (tokens) setAuthCookies(next, tokens);
  if (response.status === 401) clearAuthCookies(next);
  return next;
}

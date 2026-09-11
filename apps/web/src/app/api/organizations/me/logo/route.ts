import { NextResponse } from "next/server";

import { apiFetch } from "@/lib/api/server";
import { clearAuthCookies, setAuthCookies } from "@/lib/auth/session";

export async function POST(request: Request) {
  const form = await request.formData();
  const { response, tokens } = await apiFetch("/organizations/me/logo", {
    method: "POST",
    body: form,
  });
  const data = await response.json().catch(() => ({}));
  const next = NextResponse.json(data, { status: response.status });
  if (tokens) setAuthCookies(next, tokens);
  if (response.status === 401) clearAuthCookies(next);
  return next;
}

export async function DELETE() {
  const { response, tokens } = await apiFetch("/organizations/me/logo", {
    method: "DELETE",
  });
  const data = await response.json().catch(() => ({}));
  const next = NextResponse.json(data, { status: response.status });
  if (tokens) setAuthCookies(next, tokens);
  if (response.status === 401) clearAuthCookies(next);
  return next;
}

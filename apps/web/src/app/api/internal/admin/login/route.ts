import { NextResponse } from "next/server";

import { setAdminCookie } from "@/lib/admin/session";
import { getApiUrl } from "@/lib/config";

export async function POST(request: Request) {
  const body = await request.json().catch(() => ({}));
  const upstream = await fetch(`${getApiUrl()}/internal/admin/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });
  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    return NextResponse.json(data, { status: upstream.status });
  }
  const response = NextResponse.json({ ok: true });
  setAdminCookie(response, data.access_token);
  return response;
}

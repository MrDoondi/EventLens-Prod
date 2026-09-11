import { NextResponse } from "next/server";

import { setAuthCookies } from "@/lib/auth/session";
import { getApiUrl } from "@/lib/config";

export async function POST(request: Request) {
  const body = await request.json();
  const upstream = await fetch(`${getApiUrl()}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    return NextResponse.json(data, { status: upstream.status });
  }
  const response = NextResponse.json(data);
  setAuthCookies(response, data);
  return response;
}

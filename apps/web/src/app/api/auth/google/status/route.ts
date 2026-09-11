import { NextResponse } from "next/server";

import { getApiUrl } from "@/lib/config";

export async function GET() {
  const upstream = await fetch(`${getApiUrl()}/auth/google/status`, {
    cache: "no-store",
  });
  const data = await upstream.json().catch(() => ({ configured: false }));
  return NextResponse.json(data, { status: upstream.status });
}

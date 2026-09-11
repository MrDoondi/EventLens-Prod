import { NextResponse } from "next/server";

import { getApiUrl } from "@/lib/config";

export async function GET() {
  const upstream = await fetch(`${getApiUrl()}/meta/face`, { cache: "no-store" });
  const data = await upstream.json().catch(() => ({}));
  return NextResponse.json(data, { status: upstream.status });
}

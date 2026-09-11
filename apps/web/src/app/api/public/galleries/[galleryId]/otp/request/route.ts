import { NextResponse } from "next/server";

import { getApiUrl } from "@/lib/config";

type Params = { params: Promise<{ galleryId: string }> };

export async function POST(request: Request, { params }: Params) {
  const { galleryId } = await params;
  const body = await request.json().catch(() => ({}));
  const upstream = await fetch(
    `${getApiUrl()}/public/galleries/${galleryId}/otp/request`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
    },
  );
  const data = await upstream.json().catch(() => ({}));
  return NextResponse.json(data, { status: upstream.status });
}

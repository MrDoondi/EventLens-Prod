import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { guestSessionCookieName } from "@/lib/auth/guest-session";
import { getApiUrl } from "@/lib/config";

type Params = { params: Promise<{ galleryId: string }> };

export async function POST(request: Request, { params }: Params) {
  const { galleryId } = await params;
  const cookieStore = await cookies();
  const token = cookieStore.get(guestSessionCookieName(galleryId))?.value;
  const body = await request.text();
  const headers: HeadersInit = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers["X-Guest-Session"] = token;
  }
  const upstream = await fetch(
    `${getApiUrl()}/public/galleries/${galleryId}/download-hd-zip`,
    {
      method: "POST",
      body,
      cache: "no-store",
      headers,
    },
  );

  if (!upstream.ok) {
    const data = await upstream.json().catch(() => ({}));
    return NextResponse.json(data, { status: upstream.status });
  }

  const blob = await upstream.arrayBuffer();
  const disposition =
    upstream.headers.get("Content-Disposition") ??
    'attachment; filename="photos-hd.zip"';
  return new NextResponse(blob, {
    status: 200,
    headers: {
      "Content-Type": "application/zip",
      "Content-Disposition": disposition,
      "Cache-Control": "no-store",
    },
  });
}

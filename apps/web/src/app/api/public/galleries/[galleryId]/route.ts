import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { guestSessionCookieName } from "@/lib/auth/guest-session";
import { getApiUrl } from "@/lib/config";

type Params = { params: Promise<{ galleryId: string }> };

export async function GET(_request: Request, { params }: Params) {
  const { galleryId } = await params;
  const cookieStore = await cookies();
  const token = cookieStore.get(guestSessionCookieName(galleryId))?.value;
  const headers: HeadersInit = {};
  if (token) {
    headers["X-Guest-Session"] = token;
  }
  const upstream = await fetch(`${getApiUrl()}/public/galleries/${galleryId}`, {
    cache: "no-store",
    headers,
  });
  const data = await upstream.json().catch(() => ({}));
  return NextResponse.json(data, { status: upstream.status });
}

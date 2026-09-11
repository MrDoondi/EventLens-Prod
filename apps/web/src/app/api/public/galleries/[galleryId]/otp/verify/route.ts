import { NextResponse } from "next/server";

import { setGuestSessionCookie } from "@/lib/auth/guest-session";
import { getApiUrl } from "@/lib/config";

type Params = { params: Promise<{ galleryId: string }> };

export async function POST(request: Request, { params }: Params) {
  const { galleryId } = await params;
  const body = await request.json().catch(() => ({}));
  const upstream = await fetch(
    `${getApiUrl()}/public/galleries/${galleryId}/otp/verify`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
    },
  );
  const data = await upstream.json().catch(() => ({}));
  const response = NextResponse.json(data, { status: upstream.status });
  if (
    upstream.ok &&
    typeof data?.guest_session_token === "string" &&
    typeof data?.expires_in_seconds === "number"
  ) {
    setGuestSessionCookie(
      response,
      galleryId,
      data.guest_session_token,
      data.expires_in_seconds,
    );
  }
  return response;
}

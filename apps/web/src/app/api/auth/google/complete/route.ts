import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { setAuthCookies } from "@/lib/auth/session";
import { getApiUrl } from "@/lib/config";

const PENDING_COOKIE = "eventlens_google_auth_pending";

export async function POST(request: Request) {
  const body = await request.json().catch(() => ({}));
  const organizationName =
    typeof body?.organization_name === "string" ? body.organization_name : "";
  const cookieStore = await cookies();
  const pendingToken = cookieStore.get(PENDING_COOKIE)?.value;

  if (!pendingToken) {
    return NextResponse.json(
      {
        error: {
          code: "google_pending_missing",
          message: "Google signup expired. Start again with Google.",
        },
      },
      { status: 401 },
    );
  }

  const upstream = await fetch(`${getApiUrl()}/auth/google/complete`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      pending_token: pendingToken,
      organization_name: organizationName,
    }),
    cache: "no-store",
  });
  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    return NextResponse.json(data, { status: upstream.status });
  }

  const response = NextResponse.json(data, { status: 201 });
  setAuthCookies(response, data);
  response.cookies.set(PENDING_COOKIE, "", { path: "/", maxAge: 0 });
  return response;
}

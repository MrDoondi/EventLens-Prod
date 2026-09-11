import { cookies } from "next/headers";
import { NextResponse } from "next/server";

const PENDING_COOKIE = "eventlens_google_auth_pending";

/** Soft check: pending Google signup cookie present (does not consume). */
export async function GET() {
  const cookieStore = await cookies();
  const pending = cookieStore.get(PENDING_COOKIE)?.value;
  if (!pending) {
    return NextResponse.json({ ok: false }, { status: 401 });
  }
  return NextResponse.json({ ok: true });
}

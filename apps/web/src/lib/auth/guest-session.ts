import type { NextResponse } from "next/server";

/**
 * Opaque guest session after phone OTP.
 * sameSite=lax + httpOnly; secure when COOKIE_SECURE or production.
 */
const useSecureCookies =
  process.env.COOKIE_SECURE === "true" || process.env.NODE_ENV === "production";

const baseCookieOptions = {
  httpOnly: true,
  sameSite: "lax" as const,
  secure: useSecureCookies,
  path: "/",
};

export function guestSessionCookieName(galleryId: string): string {
  return `eventlens_guest_${galleryId}`;
}

export function setGuestSessionCookie(
  response: NextResponse,
  galleryId: string,
  token: string,
  maxAgeSeconds: number,
): void {
  response.cookies.set(guestSessionCookieName(galleryId), token, {
    ...baseCookieOptions,
    maxAge: maxAgeSeconds,
  });
}

export function clearGuestSessionCookie(
  response: NextResponse,
  galleryId: string,
): void {
  response.cookies.set(guestSessionCookieName(galleryId), "", {
    ...baseCookieOptions,
    maxAge: 0,
  });
}

import { cookies } from "next/headers";
import type { NextResponse } from "next/server";

/**
 * Secure cookies in production, or when COOKIE_SECURE=true (e.g. HTTPS staging).
 * sameSite=lax is correct for same-site BFF (web → /api → backend).
 */
const useSecureCookies =
  process.env.COOKIE_SECURE === "true" || process.env.NODE_ENV === "production";

export const AUTH_COOKIE_NAMES = {
  accessToken: "eventlens_access_token",
  refreshToken: "eventlens_refresh_token",
} as const;

const baseCookieOptions = {
  httpOnly: true,
  sameSite: "lax" as const,
  secure: useSecureCookies,
  path: "/",
};

export type AuthTokens = {
  access_token: string;
  refresh_token: string;
};

export async function getAccessToken(): Promise<string | undefined> {
  const cookieStore = await cookies();
  return cookieStore.get(AUTH_COOKIE_NAMES.accessToken)?.value;
}

export async function getRefreshToken(): Promise<string | undefined> {
  const cookieStore = await cookies();
  return cookieStore.get(AUTH_COOKIE_NAMES.refreshToken)?.value;
}

export function setAuthCookies(response: NextResponse, auth: AuthTokens): void {
  response.cookies.set(AUTH_COOKIE_NAMES.accessToken, auth.access_token, {
    ...baseCookieOptions,
    maxAge: 60 * 15,
  });
  response.cookies.set(AUTH_COOKIE_NAMES.refreshToken, auth.refresh_token, {
    ...baseCookieOptions,
    maxAge: 60 * 60 * 24 * 7,
  });
}

export function clearAuthCookies(response: NextResponse): void {
  response.cookies.set(AUTH_COOKIE_NAMES.accessToken, "", {
    ...baseCookieOptions,
    maxAge: 0,
  });
  response.cookies.set(AUTH_COOKIE_NAMES.refreshToken, "", {
    ...baseCookieOptions,
    maxAge: 0,
  });
}

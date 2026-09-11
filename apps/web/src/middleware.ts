import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

import { ADMIN_COOKIE_NAME } from "@/lib/admin/constants";
import { AUTH_COOKIE_NAMES } from "@/lib/auth/session";

export function middleware(request: NextRequest) {
  const path = request.nextUrl.pathname;

  if (path.startsWith("/admin")) {
    if (path === "/admin/login") {
      return NextResponse.next();
    }
    const admin = request.cookies.get(ADMIN_COOKIE_NAME)?.value;
    if (!admin) {
      const login = new URL("/admin/login", request.url);
      login.searchParams.set("next", path);
      return NextResponse.redirect(login);
    }
    return NextResponse.next();
  }

  const access = request.cookies.get(AUTH_COOKIE_NAMES.accessToken)?.value;
  const refresh = request.cookies.get(AUTH_COOKIE_NAMES.refreshToken)?.value;
  if (!access && !refresh) {
    const login = new URL("/login", request.url);
    login.searchParams.set("next", path);
    return NextResponse.redirect(login);
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*", "/admin", "/admin/:path*"],
};

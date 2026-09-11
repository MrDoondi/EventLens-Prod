import { NextResponse } from "next/server";

import { getAdminToken, setAdminCookie, clearAdminCookie } from "@/lib/admin/session";
import { getApiUrl } from "@/lib/config";

async function adminAuthHeaders(init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  const token = await getAdminToken();
  if (!token) return { headers: null as Headers | null, token: null as string | null };
  headers.set("Authorization", `Bearer ${token}`);
  return { headers, token };
}

export async function adminJsonProxy(path: string, init: RequestInit = {}) {
  const { headers, token } = await adminAuthHeaders(init);
  if (!headers || !token) {
    return NextResponse.json(
      { error: { code: "unauthorized", message: "Unauthorized" } },
      { status: 401 },
    );
  }
  const response = await fetch(`${getApiUrl()}${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });
  const data = await response.json().catch(() => ({}));
  const next = NextResponse.json(data, { status: response.status });
  if (response.status === 401) clearAdminCookie(next);
  else setAdminCookie(next, token);
  return next;
}

export async function adminEmptyProxy(path: string, init: RequestInit = {}) {
  const { headers, token } = await adminAuthHeaders(init);
  if (!headers || !token) {
    return NextResponse.json(
      { error: { code: "unauthorized", message: "Unauthorized" } },
      { status: 401 },
    );
  }
  const response = await fetch(`${getApiUrl()}${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });
  if (response.status === 204) {
    const next = new NextResponse(null, { status: 204 });
    setAdminCookie(next, token);
    return next;
  }
  const data = await response.json().catch(() => ({}));
  const next = NextResponse.json(data, { status: response.status });
  if (response.status === 401) clearAdminCookie(next);
  else setAdminCookie(next, token);
  return next;
}

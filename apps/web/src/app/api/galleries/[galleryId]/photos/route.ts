import { NextResponse } from "next/server";

import { apiFetch } from "@/lib/api/server";
import { clearAuthCookies, setAuthCookies } from "@/lib/auth/session";

type Params = { params: Promise<{ galleryId: string }> };

export async function GET(_request: Request, { params }: Params) {
  const { galleryId } = await params;
  const { response, tokens } = await apiFetch(`/galleries/${galleryId}/photos`);
  const data = await response.json().catch(() => ({}));
  const next = NextResponse.json(data, { status: response.status });
  if (tokens) setAuthCookies(next, tokens);
  if (response.status === 401) clearAuthCookies(next);
  return next;
}

export async function POST(request: Request, { params }: Params) {
  const { galleryId } = await params;
  const form = await request.formData();
  const { response, tokens } = await apiFetch(`/galleries/${galleryId}/photos`, {
    method: "POST",
    body: form,
  });
  const data = await response.json().catch(() => ({}));
  const next = NextResponse.json(data, { status: response.status });
  if (tokens) setAuthCookies(next, tokens);
  if (response.status === 401) clearAuthCookies(next);
  return next;
}

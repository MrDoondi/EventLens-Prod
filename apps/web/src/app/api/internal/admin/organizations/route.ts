import { NextResponse } from "next/server";

import { adminJsonProxy } from "@/lib/admin/proxy";

export async function GET(request: Request) {
  const url = new URL(request.url);
  const q = url.searchParams.get("q");
  const path = q
    ? `/internal/admin/organizations?q=${encodeURIComponent(q)}`
    : "/internal/admin/organizations";
  return adminJsonProxy(path);
}

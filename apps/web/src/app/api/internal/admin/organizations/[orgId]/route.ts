import { adminEmptyProxy, adminJsonProxy } from "@/lib/admin/proxy";

type RouteContext = { params: Promise<{ orgId: string }> };

export async function GET(_request: Request, context: RouteContext) {
  const { orgId } = await context.params;
  return adminJsonProxy(`/internal/admin/organizations/${orgId}`);
}

export async function PATCH(request: Request, context: RouteContext) {
  const { orgId } = await context.params;
  const body = await request.json().catch(() => ({}));
  return adminJsonProxy(`/internal/admin/organizations/${orgId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function DELETE(request: Request, context: RouteContext) {
  const { orgId } = await context.params;
  const body = await request.json().catch(() => ({}));
  return adminEmptyProxy(`/internal/admin/organizations/${orgId}`, {
    method: "DELETE",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

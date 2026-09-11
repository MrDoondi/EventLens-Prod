import { emptyProxy, jsonProxy } from "@/lib/api/server";

type Params = { params: Promise<{ galleryId: string }> };

export async function GET(_request: Request, { params }: Params) {
  const { galleryId } = await params;
  return jsonProxy(`/galleries/${galleryId}`);
}

export async function PATCH(request: Request, { params }: Params) {
  const { galleryId } = await params;
  const body = await request.json();
  return jsonProxy(`/galleries/${galleryId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function DELETE(_request: Request, { params }: Params) {
  const { galleryId } = await params;
  return emptyProxy(`/galleries/${galleryId}`, { method: "DELETE" });
}

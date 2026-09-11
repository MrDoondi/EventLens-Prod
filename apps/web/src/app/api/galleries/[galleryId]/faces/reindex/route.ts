import { jsonProxy } from "@/lib/api/server";

type Params = { params: Promise<{ galleryId: string }> };

export async function POST(_request: Request, { params }: Params) {
  const { galleryId } = await params;
  return jsonProxy(`/galleries/${galleryId}/faces/reindex`, { method: "POST" });
}

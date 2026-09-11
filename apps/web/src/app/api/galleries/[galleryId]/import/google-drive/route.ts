import { jsonProxy } from "@/lib/api/server";

type Params = { params: Promise<{ galleryId: string }> };

export async function POST(request: Request, { params }: Params) {
  const { galleryId } = await params;
  const body = await request.text();
  return jsonProxy(`/integrations/google/galleries/${galleryId}/import`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
  });
}

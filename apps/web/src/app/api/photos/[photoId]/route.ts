import { emptyProxy } from "@/lib/api/server";

type Params = { params: Promise<{ photoId: string }> };

export async function DELETE(_request: Request, { params }: Params) {
  const { photoId } = await params;
  return emptyProxy(`/photos/${photoId}`, { method: "DELETE" });
}

import { emptyProxy, jsonProxy } from "@/lib/api/server";

type Params = { params: Promise<{ eventId: string }> };

export async function GET(_request: Request, { params }: Params) {
  const { eventId } = await params;
  return jsonProxy(`/events/${eventId}`);
}

export async function PATCH(request: Request, { params }: Params) {
  const { eventId } = await params;
  const body = await request.json();
  return jsonProxy(`/events/${eventId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function DELETE(_request: Request, { params }: Params) {
  const { eventId } = await params;
  return emptyProxy(`/events/${eventId}`, { method: "DELETE" });
}

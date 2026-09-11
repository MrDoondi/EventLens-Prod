import { jsonProxy } from "@/lib/api/server";

type Params = { params: Promise<{ eventId: string }> };

export async function GET(_request: Request, { params }: Params) {
  const { eventId } = await params;
  return jsonProxy(`/events/${eventId}/galleries`);
}

export async function POST(request: Request, { params }: Params) {
  const { eventId } = await params;
  const body = await request.json();
  return jsonProxy(`/events/${eventId}/galleries`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

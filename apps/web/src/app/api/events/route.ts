import { jsonProxy } from "@/lib/api/server";

export async function GET() {
  return jsonProxy("/events");
}

export async function POST(request: Request) {
  const body = await request.json();
  return jsonProxy("/events", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

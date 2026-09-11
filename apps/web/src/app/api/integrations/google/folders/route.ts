import { jsonProxy } from "@/lib/api/server";

export async function GET() {
  return jsonProxy("/integrations/google/folders");
}

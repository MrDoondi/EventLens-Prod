import { emptyProxy, jsonProxy } from "@/lib/api/server";

export async function DELETE() {
  return emptyProxy("/integrations/google/connection", { method: "DELETE" });
}

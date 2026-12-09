import { forwardJson } from "@/lib/proxy";

export async function POST(request: Request) {
  return forwardJson(request, "/api/v1/instagram/connect");
}

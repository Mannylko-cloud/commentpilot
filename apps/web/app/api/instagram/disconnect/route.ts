import { forwardEmptyPost } from "@/lib/proxy";

export async function POST(request: Request) {
  return forwardEmptyPost(request, "/api/v1/instagram/disconnect");
}

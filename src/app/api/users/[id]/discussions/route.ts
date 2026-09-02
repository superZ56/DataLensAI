import { NextResponse } from "next/server";
import { createDiscussionSchema } from "@/server/schemas";
import { discussionService } from "@/server/services/discussionService";
import { getSessionUser } from "@/server/auth";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(_request: Request, { params }: RouteContext) {
  const user = await getSessionUser();
  if (!user) {
    return NextResponse.json({ error: "Non authentifié" }, { status: 401 });
  }
  const { id } = await params;
  if (id !== user.id) {
    return NextResponse.json({ error: "Accès interdit" }, { status: 403 });
  }
  const discussions = await discussionService.listByUser(user.id);
  return NextResponse.json(discussions);
}

export async function POST(request: Request, { params }: RouteContext) {
  const user = await getSessionUser();
  if (!user) {
    return NextResponse.json({ error: "Non authentifié" }, { status: 401 });
  }
  const { id } = await params;
  // Le userId de l'URL ne fait pas autorite : seul l'utilisateur connecté
  // peut creer une discussion a son nom.
  if (id !== user.id) {
    return NextResponse.json({ error: "Accès interdit" }, { status: 403 });
  }
  const body = await request.json().catch(() => null);
  const parsed = createDiscussionSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: parsed.error.flatten().fieldErrors }, { status: 400 });
  }
  const discussion = await discussionService.create(user.id, parsed.data.title);
  return NextResponse.json(discussion, { status: 201 });
}

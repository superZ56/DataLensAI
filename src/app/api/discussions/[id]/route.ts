import { NextResponse } from "next/server";
import { updateDiscussionSchema } from "@/server/schemas";
import { discussionService } from "@/server/services/discussionService";
import { getSessionUser } from "@/server/auth";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(_request: Request, { params }: RouteContext) {
  const user = await getSessionUser();
  if (!user) {
    return NextResponse.json({ error: "Non authentifié" }, { status: 401 });
  }
  const { id } = await params;
  // 404 (et non 403) pour ne pas reveler l'existence d'une discussion etrangere
  const discussion = await discussionService.getForUser(id, user.id);
  if (!discussion) {
    return NextResponse.json({ error: "Discussion introuvable" }, { status: 404 });
  }
  return NextResponse.json(discussion);
}

export async function PUT(request: Request, { params }: RouteContext) {
  const user = await getSessionUser();
  if (!user) {
    return NextResponse.json({ error: "Non authentifié" }, { status: 401 });
  }
  const { id } = await params;
  const owned = await discussionService.getForUser(id, user.id);
  if (!owned) {
    return NextResponse.json({ error: "Discussion introuvable" }, { status: 404 });
  }
  const body = await request.json().catch(() => null);
  const parsed = updateDiscussionSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: parsed.error.flatten().fieldErrors }, { status: 400 });
  }
  try {
    const discussion = await discussionService.rename(id, parsed.data.title);
    return NextResponse.json(discussion);
  } catch {
    return NextResponse.json({ error: "Discussion introuvable" }, { status: 404 });
  }
}

export async function DELETE(_request: Request, { params }: RouteContext) {
  const user = await getSessionUser();
  if (!user) {
    return NextResponse.json({ error: "Non authentifié" }, { status: 401 });
  }
  const { id } = await params;
  const owned = await discussionService.getForUser(id, user.id);
  if (!owned) {
    return NextResponse.json({ error: "Discussion introuvable" }, { status: 404 });
  }
  try {
    await discussionService.delete(id);
    return NextResponse.json({ ok: true });
  } catch {
    return NextResponse.json({ error: "Discussion introuvable" }, { status: 404 });
  }
}

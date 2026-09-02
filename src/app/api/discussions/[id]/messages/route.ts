import { NextResponse } from "next/server";
import { createMessageSchema } from "@/server/schemas";
import { messageService } from "@/server/services/messageService";
import { discussionService } from "@/server/services/discussionService";
import { DEFAULT_DISCUSSION_TITLE } from "@/server/repositories/discussionRepository";
import { getSessionUser } from "@/server/auth";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(_request: Request, { params }: RouteContext) {
  const user = await getSessionUser();
  if (!user) {
    return NextResponse.json({ error: "Non authentifié" }, { status: 401 });
  }
  const { id } = await params;
  const owned = await discussionService.getForUser(id, user.id);
  if (!owned) {
    return NextResponse.json({ error: "Discussion introuvable" }, { status: 404 });
  }
  const messages = await messageService.listByDiscussion(id);
  return NextResponse.json(messages);
}

export async function POST(request: Request, { params }: RouteContext) {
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
  const parsed = createMessageSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: parsed.error.flatten().fieldErrors }, { status: 400 });
  }
  try {
    // Auto-titre : la premiere question devient le titre de la discussion
    if (owned.title === DEFAULT_DISCUSSION_TITLE) {
      await discussionService.rename(id, parsed.data.question.slice(0, 40));
    }
    const message = await messageService.create(id, parsed.data.question, parsed.data.answer);
    return NextResponse.json(message, { status: 201 });
  } catch {
    return NextResponse.json({ error: "Discussion introuvable" }, { status: 404 });
  }
}

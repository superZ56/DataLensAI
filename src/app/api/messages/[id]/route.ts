import { NextResponse } from "next/server";
import { messageService } from "@/server/services/messageService";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(_request: Request, { params }: RouteContext) {
  const { id } = await params;
  const message = await messageService.getById(id);
  if (!message) return NextResponse.json({ error: "Message introuvable" }, { status: 404 });
  return NextResponse.json(message);
}

export async function DELETE(_request: Request, { params }: RouteContext) {
  const { id } = await params;
  try {
    await messageService.delete(id);
    return NextResponse.json({ ok: true });
  } catch {
    return NextResponse.json({ error: "Message introuvable" }, { status: 404 });
  }
}
import { NextResponse } from "next/server";
import { createUserSchema } from "@/server/schemas";
import { userService } from "@/server/services/userService";

export async function GET() {
  const users = await userService.list();
  return NextResponse.json(users);
}

export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  const parsed = createUserSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: parsed.error.flatten().fieldErrors }, { status: 400 });
  }
  try {
    const user = await userService.register(parsed.data.pseudo, parsed.data.email, parsed.data.password);
    return NextResponse.json(user, { status: 201 });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Erreur interne";
    return NextResponse.json({ error: message }, { status: 409 });
  }
}
import { NextResponse } from "next/server";
import { loginSchema } from "@/server/schemas";
import { userService } from "@/server/services/userService";
import { setSessionCookie } from "@/server/auth";

export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  const parsed = loginSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: "Email et mot de passe requis" }, { status: 400 });
  }

  const user = await userService.login(parsed.data.email, parsed.data.password);
  if (!user) {
    return NextResponse.json({ error: "Identifiants invalides" }, { status: 401 });
  }

  const response = NextResponse.json({ user });
  await setSessionCookie(response, user.id);
  return response;
}

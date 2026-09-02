import { cookies } from "next/headers";
import type { NextResponse } from "next/server";
import { userRepository } from "@/server/repositories/userRepository";
import { SESSION_COOKIE, SESSION_MAX_AGE, signToken, verifyToken } from "@/server/jwt";

type DbUser = {
  id: string;
  pseudo: string;
  email: string;
  password: string;
  createdAt: Date;
  updatedAt: Date;
};

function toPublicUser(user: DbUser) {
  return {
    id: user.id,
    pseudo: user.pseudo,
    email: user.email,
    createdAt: user.createdAt,
    updatedAt: user.updatedAt,
  };
}

export async function getSessionUser() {
  const store = await cookies();
  const token = store.get(SESSION_COOKIE)?.value;
  if (!token) return null;

  const userId = await verifyToken(token);
  if (!userId) return null;

  const user = await userRepository.findById(userId);
  if (!user) return null;

  return toPublicUser(user);
}

export async function setSessionCookie(response: NextResponse, userId: string) {
  const token = await signToken(userId);
  response.cookies.set(SESSION_COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    maxAge: SESSION_MAX_AGE,
    path: "/",
  });
}

export function clearSessionCookie(response: NextResponse) {
  response.cookies.set(SESSION_COOKIE, "", {
    httpOnly: true,
    sameSite: "lax",
    maxAge: 0,
    path: "/",
  });
}

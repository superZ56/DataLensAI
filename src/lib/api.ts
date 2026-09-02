import type { AiChartResult } from "@/charts/types";

export type PublicUser = {
  id: string;
  pseudo: string;
  email: string;
  createdAt: string;
  updatedAt: string;
};

const AI_API_URL =
  process.env.NEXT_PUBLIC_AI_API_URL || "http://localhost:8000";

async function postJson<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(data?.error ?? `Erreur ${res.status}`);
  }
  return data as T;
}

export function login(email: string, password: string) {
  return postJson<{ user: PublicUser }>("/api/auth/login", { email, password });
}

export function register(pseudo: string, email: string, password: string) {
  return postJson<{ user: PublicUser }>("/api/auth/register", { pseudo, email, password });
}

export async function askAi(question: string): Promise<AiChartResult> {
  const res = await fetch(`${AI_API_URL}/api/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    const detail =
      typeof data?.detail === "string" ? data.detail : `Erreur ${res.status}`;
    throw new Error(detail);
  }

  if (data?.error) {
    throw new Error(data.error);
  }

  return data as AiChartResult;
}

export function createDiscussion(userId: string) {
  return postJson<{ id: string }>(`/api/users/${userId}/discussions`, {});
}

export function saveMessage(discussionId: string, question: string, answer: AiChartResult) {
  return postJson<{ id: string }>(`/api/discussions/${discussionId}/messages`, {
    question,
    answer,
  });
}

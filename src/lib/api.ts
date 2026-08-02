import type { AiChartResult } from "@/charts/types";

const AI_API_URL =
  process.env.NEXT_PUBLIC_AI_API_URL || "http://localhost:8000";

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

"use client";

import { useState, type FormEvent } from "react";
import { Plus, Mic, Send, LoaderCircle } from "lucide-react";
import AiChart from "./AiChart";
import { askAi } from "@/lib/api";
import type { AiChartResult } from "@/charts/types";

interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content?: string;
  result?: AiChartResult;
  error?: string;
}

let nextId = 1;

export default function ChatInput() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const q = question.trim();
    if (!q || loading) return;

    setQuestion("");
    setMessages((prev) => [...prev, { id: nextId++, role: "user", content: q }]);
    setLoading(true);

    try {
      const result = await askAi(q);
      setMessages((prev) => [...prev, { id: nextId++, role: "assistant", result }]);
    } catch (err) {
      const error = err instanceof Error ? err.message : "Erreur inconnue";
      setMessages((prev) => [...prev, { id: nextId++, role: "assistant", error }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto w-full max-w-3xl space-y-4">
      <div className="max-h-[50vh] space-y-4 overflow-y-auto">
        {messages.map((m) =>
          m.role === "user" ? (
            <div key={m.id} className="flex justify-end">
              <div className="max-w-[85%] rounded-xl rounded-br-sm bg-zinc-900 px-4 py-2 text-sm text-white dark:bg-zinc-100 dark:text-zinc-900">
                {m.content}
              </div>
            </div>
          ) : m.result ? (
            <AiChart key={m.id} result={m.result} />
          ) : (
            <div
              key={m.id}
              className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-900/20 dark:text-red-300"
            >
              {m.error}
            </div>
          )
        )}

        {loading && (
          <div className="flex items-center gap-2 text-sm text-zinc-500">
            <LoaderCircle className="h-4 w-4 animate-spin" />
            L&apos;IA analyse la question...
          </div>
        )}
      </div>

      <form
        onSubmit={handleSubmit}
        className="flex items-center gap-2 rounded-xl border border-zinc-300 bg-white px-4 py-3 shadow-sm dark:border-zinc-700 dark:bg-zinc-900"
      >
        <button
          type="button"
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-300"
        >
          <Plus className="h-5 w-5" />
        </button>
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Pose ta question (ex: population des pays en 2024)"
          className="flex-1 bg-transparent text-sm text-zinc-900 outline-none placeholder:text-zinc-400 dark:text-zinc-100 dark:placeholder:text-zinc-500"
        />
        <button
          type="button"
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-300"
        >
          <Mic className="h-5 w-5" />
        </button>
        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-700 disabled:opacity-40 dark:hover:bg-zinc-800 dark:hover:text-zinc-300"
        >
          <Send className="h-5 w-5" />
        </button>
      </form>
    </div>
  );
}

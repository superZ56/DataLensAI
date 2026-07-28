import { Plus, Mic } from "lucide-react";

export default function ChatInput() {
  return (
    <div className="mx-auto flex w-full max-w-3xl items-center gap-2 rounded-xl border border-zinc-300 bg-white px-4 py-3 shadow-sm dark:border-zinc-700 dark:bg-zinc-900">
      <button className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-300">
        <Plus className="h-5 w-5" />
      </button>
      <input
        type="text"
        placeholder="Ask a question"
        className="flex-1 bg-transparent text-sm text-zinc-900 outline-none placeholder:text-zinc-400 dark:text-zinc-100 dark:placeholder:text-zinc-500"
      />
      <button className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-300">
        <Mic className="h-5 w-5" />
      </button>
    </div>
  );
}
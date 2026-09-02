"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { MessageSquare, Plus, Star, FolderKanban } from "lucide-react";
import type { LucideIcon } from "lucide-react";

export interface RecentDiscussion {
  id: string;
  title: string;
  dateLabel: string;
}

interface NavItem {
  label: string;
  icon: LucideIcon;
  disabled?: boolean;
}

interface NavBarProps {
  discussions: RecentDiscussion[];
}

const items: NavItem[] = [
  { label: "Favoris", icon: Star, disabled: true },
  { label: "Projets", icon: FolderKanban, disabled: true },
];

function startNewChat() {
  window.dispatchEvent(new CustomEvent("datalens:new-chat"));
}

export default function NavBar({ discussions }: NavBarProps) {
  const pathname = usePathname();
  const router = useRouter();

  // Une discussion creee en plein chat n'existe pas encore dans la liste
  // rendue cote serveur : router.refresh() re-execute le layout.
  useEffect(() => {
    const refresh = () => router.refresh();
    window.addEventListener("datalens:discussions-changed", refresh);
    return () => window.removeEventListener("datalens:discussions-changed", refresh);
  }, [router]);

  return (
    <nav className="flex flex-col bg-white p-4 dark:bg-zinc-950">
      <div className="mb-8 text-xl font-bold tracking-tight">DataLensAI</div>
      <button
        onClick={startNewChat}
        className="flex w-full items-center gap-3 rounded-lg border border-zinc-300 px-3 py-2 text-sm font-medium text-zinc-700 transition-colors hover:bg-zinc-100 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-800"
      >
        <Plus className="h-5 w-5" />
        Nouveau chat
      </button>
      <ul className="mt-4 flex flex-col gap-1">
        {items.map((item) => (
          <li key={item.label}>
            <button
              disabled={item.disabled}
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-zinc-600 transition-colors hover:bg-zinc-100 hover:text-zinc-900 disabled:cursor-not-allowed disabled:opacity-50 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
            >
              <item.icon className="h-5 w-5" />
              {item.label}
              {item.disabled && (
                <span className="ml-auto rounded-full bg-zinc-100 px-2 py-0.5 text-[10px] font-medium text-zinc-400 dark:bg-zinc-800 dark:text-zinc-500">
                  Bientôt
                </span>
              )}
            </button>
          </li>
        ))}
      </ul>

      <div className="mt-6 px-3 text-xs font-semibold uppercase tracking-wide text-zinc-400 dark:text-zinc-500">
        Récents
      </div>
      {discussions.length === 0 ? (
        <p className="mt-2 px-3 text-xs text-zinc-400 dark:text-zinc-500">
          Aucune discussion pour l&apos;instant
        </p>
      ) : (
        <ul className="mt-2 flex flex-col gap-0.5">
          {discussions.map((d) => {
            const active = pathname === `/d/${d.id}`;
            return (
              <li key={d.id}>
                <Link
                  href={`/d/${d.id}`}
                  className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                    active
                      ? "bg-zinc-100 font-medium text-zinc-900 dark:bg-zinc-800 dark:text-zinc-50"
                      : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
                  }`}
                >
                  <MessageSquare className="h-4 w-4 shrink-0" />
                  <span className="truncate">{d.title}</span>
                  <span className="ml-auto shrink-0 text-[11px] text-zinc-400 dark:text-zinc-500">
                    {d.dateLabel}
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </nav>
  );
}

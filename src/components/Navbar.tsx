import { LucideIcon } from "lucide-react";

interface NavItem {
  label: string;
  icon: LucideIcon;
}

interface NavBarProps {
  items: NavItem[];
}

export default function NavBar({ items }: NavBarProps) {
  return (
    <nav className="flex  flex-col  border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-950">
      <div className="mb-8 text-xl font-bold tracking-tight">DataLensAI</div>
      <ul className="flex flex-col gap-1">
        {items.map((item) => (
          <li key={item.label}>
            <button className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-zinc-600 transition-colors hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-50">
              <item.icon className="h-5 w-5" />
              {item.label}
            </button>
          </li>
        ))}
      </ul>
    </nav>
  );
}
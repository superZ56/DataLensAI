import type { Metadata } from "next";
import { Home, MessageSquare, BarChart3, Settings } from "lucide-react";
import NavBar from "@/components/Navbar";
import ChatInput from "@/components/ChatInput";
import UserCard from "@/components/UserCard";
import "./globals.css";

export const metadata: Metadata = {
  title: "DataLensAI",
  description: "AI-powered data visualization platform",
};

// elements de la Navbar

const navItems = [
  { label: "Home", icon: Home },
  { label: "Chats", icon: MessageSquare },
  { label: "Dashboard", icon: BarChart3 },
  { label: "Settings", icon: Settings },
];


const currentUser = { name: "John Doe", avatarUrl: null };

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="flex h-full font-sans">
        <div className="flex w-64 flex-col border-r border-zinc-200 dark:border-zinc-800">
          <NavBar items={navItems} />
          <div className="mt-auto p-3">
            <UserCard name={currentUser.name} avatarUrl={currentUser.avatarUrl} />
          </div>
        </div>
        <div className="flex flex-1 flex-col">
          <main className="flex-1 overflow-y-auto">{children}</main>
          <footer className="border-t border-zinc-200 p-4 dark:border-zinc-800">
            <ChatInput />
          </footer>
        </div>
    </body>
    </html>
  );
}

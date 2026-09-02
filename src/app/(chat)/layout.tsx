import { redirect } from "next/navigation";
import NavBar from "@/components/Navbar";
import UserCard from "@/components/UserCard";
import LogoutButton from "@/components/LogoutButton";
import { getSessionUser } from "@/server/auth";
import { discussionService } from "@/server/services/discussionService";

export default async function ChatLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const user = await getSessionUser();
  if (!user) redirect("/login");

  const discussions = await discussionService.listByUser(user.id);

  // Le formatage de la date est fait cote serveur : evite tout mismatch
  // d'hydratation (fuseau/locale differents entre serveur et navigateur).
  const dateFormatter = new Intl.DateTimeFormat("fr-FR", {
    day: "numeric",
    month: "short",
  });
  const recentDiscussions = discussions.map((d) => ({
    id: d.id,
    title: d.title,
    dateLabel: dateFormatter.format(d.updatedAt),
  }));

  return (
    <div className="flex w-full">
      <div className="flex w-64 flex-col border-r border-zinc-200 dark:border-zinc-800">
        <NavBar discussions={recentDiscussions} />
        <div className="mt-auto space-y-2 p-3">
          <UserCard name={user.pseudo} avatarUrl={null} />
          <LogoutButton />
        </div>
      </div>
      <div className="flex flex-1 flex-col">
        <main className="flex-1 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}

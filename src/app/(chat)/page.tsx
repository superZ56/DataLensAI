import { redirect } from "next/navigation";
import ChatView from "@/components/ChatView";
import { getSessionUser } from "@/server/auth";

export default async function Home() {
  const user = await getSessionUser();
  if (!user) redirect("/login");

  return <ChatView userId={user.id} />;
}

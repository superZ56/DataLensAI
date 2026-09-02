import { notFound, redirect } from "next/navigation";
import ChatView from "@/components/ChatView";
import type { ChatMessage } from "@/components/ChatView";
import type { AiChartResult } from "@/charts/types";
import { getSessionUser } from "@/server/auth";
import { discussionService } from "@/server/services/discussionService";

type RouteContext = { params: Promise<{ id: string }> };

export default async function DiscussionPage({ params }: RouteContext) {
  const user = await getSessionUser();
  if (!user) redirect("/login");

  const { id } = await params;
  const discussion = await discussionService.getForUser(id, user.id);
  if (!discussion) notFound();

  // Chaque AiMessage stocke un couple question/reponse : on le decompose
  // en deux bulles de chat pour reconstruire le fil complet.
  const initialMessages: ChatMessage[] = discussion.messages.flatMap((m) => [
    { id: `${m.id}-q`, role: "user", content: m.question },
    { id: `${m.id}-a`, role: "assistant", result: m.answer as unknown as AiChartResult },
  ]);

  return (
    <ChatView
      key={discussion.id}
      userId={user.id}
      discussionId={discussion.id}
      initialMessages={initialMessages}
    />
  );
}

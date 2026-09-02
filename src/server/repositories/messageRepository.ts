import { Prisma } from "@/generated/prisma/client";
import type { AiChartResult } from "@/charts/types";
import prisma from "@/server/db";

export const messageRepository = {
  create(discussionId: string, question: string, answer: AiChartResult) {
    return prisma.aiMessage.create({
      data: {
        discussionId,
        question,
        answer: answer as unknown as Prisma.InputJsonValue,
      },
    });
  },

  findById(id: string) {
    return prisma.aiMessage.findUnique({ where: { id } });
  },

  listByDiscussion(discussionId: string) {
    return prisma.aiMessage.findMany({
      where: { discussionId },
      orderBy: { createdAt: "asc" },
    });
  },

  delete(id: string) {
    return prisma.aiMessage.delete({ where: { id } });
  },
};
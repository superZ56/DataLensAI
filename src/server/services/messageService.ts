import type { AiChartResult } from "@/charts/types";
import { messageRepository } from "@/server/repositories/messageRepository";

export const messageService = {
  create(discussionId: string, question: string, answer: AiChartResult) {
    return messageRepository.create(discussionId, question, answer);
  },

  getById(id: string) {
    return messageRepository.findById(id);
  },

  listByDiscussion(discussionId: string) {
    return messageRepository.listByDiscussion(discussionId);
  },

  delete(id: string) {
    return messageRepository.delete(id);
  },
};
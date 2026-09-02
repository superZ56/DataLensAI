import { discussionRepository } from "@/server/repositories/discussionRepository";

export const discussionService = {
  create(userId: string, title?: string) {
    return discussionRepository.create(userId, title);
  },

  getById(id: string) {
    return discussionRepository.findById(id);
  },

  // Acces proprietaire-obligatoire : null si la discussion est inexistante
  // ou appartient a un autre utilisateur (404 cote route).
  getForUser(id: string, userId: string) {
    return discussionRepository.findUserDiscussion(id, userId);
  },

  listByUser(userId: string, take?: number) {
    return discussionRepository.listByUser(userId, take);
  },

  rename(id: string, title: string) {
    return discussionRepository.rename(id, title);
  },

  delete(id: string) {
    return discussionRepository.delete(id);
  },
};
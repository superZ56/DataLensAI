import prisma from "@/server/db";

// Miroir de la valeur @default du schema.prisma : permet de detecter une
// discussion pas encore titree par l'utilisateur.
export const DEFAULT_DISCUSSION_TITLE = "Nouvelle discussion";

export const discussionRepository = {
  create(userId: string, title = DEFAULT_DISCUSSION_TITLE) {
    return prisma.discussion.create({ data: { userId, title } });
  },

  findById(id: string) {
    return prisma.discussion.findUnique({
      where: { id },
      include: { messages: { orderBy: { createdAt: "asc" } } },
    });
  },

  // findFirst + couple id/userId : garantit que la discussion appartient bien
  // a l'utilisateur avant tout acces (findUnique ne peut pas combiner les deux).
  findUserDiscussion(id: string, userId: string) {
    return prisma.discussion.findFirst({
      where: { id, userId },
      include: { messages: { orderBy: { createdAt: "asc" } } },
    });
  },

  listByUser(userId: string, take = 10) {
    return prisma.discussion.findMany({
      where: { userId },
      orderBy: { updatedAt: "desc" },
      take,
    });
  },

  rename(id: string, title: string) {
    return prisma.discussion.update({ where: { id }, data: { title } });
  },

  delete(id: string) {
    return prisma.discussion.delete({ where: { id } });
  },
};
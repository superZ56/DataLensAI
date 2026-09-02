import prisma from "@/server/db";

export const userRepository = {
  create(data: { pseudo: string; email: string; password: string }) {
    return prisma.user.create({ data });
  },

  findById(id: string) {
    return prisma.user.findUnique({ where: { id } });
  },

  findByPseudo(pseudo: string) {
    return prisma.user.findUnique({ where: { pseudo } });
  },

  findByEmail(email: string) {
    return prisma.user.findUnique({ where: { email } });
  },

  list() {
    return prisma.user.findMany({
      orderBy: { createdAt: "desc" },
      select: { id: true, pseudo: true, createdAt: true, updatedAt: true },
    });
  },

  updatePseudo(id: string, pseudo: string) {
    return prisma.user.update({ where: { id }, data: { pseudo } });
  },

  delete(id: string) {
    return prisma.user.delete({ where: { id } });
  },
};
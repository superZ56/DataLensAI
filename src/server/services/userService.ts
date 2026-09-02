import bcrypt from "bcryptjs";
import { userRepository } from "@/server/repositories/userRepository";

type UserRow = {
  id: string;
  pseudo: string;
  email: string;
  password: string;
  createdAt: Date;
  updatedAt: Date;
};

function toPublic(user: UserRow) {
  return {
    id: user.id,
    pseudo: user.pseudo,
    email: user.email,
    createdAt: user.createdAt,
    updatedAt: user.updatedAt,
  };
}

export const userService = {
  async register(pseudo: string, email: string, password: string) {
    const existing = await userRepository.findByEmail(email);
    if (existing) throw new Error("Cet email est déjà utilisé");
    const existingPseudo = await userRepository.findByPseudo(pseudo);
    if (existingPseudo) throw new Error("Ce pseudo est déjà utilisé");
    const hashed = await bcrypt.hash(password, 10);
    return toPublic(await userRepository.create({ pseudo, email, password: hashed }));
  },

  async login(email: string, password: string) {
    const user = await userRepository.findByEmail(email);
    if (!user) return null;
    const valid = await bcrypt.compare(password, user.password);
    return valid ? toPublic(user) : null;
  },

  async getById(id: string) {
    const user = await userRepository.findById(id);
    return user ? toPublic(user) : null;
  },

  list() {
    return userRepository.list();
  },

  async updatePseudo(id: string, pseudo: string) {
    return toPublic(await userRepository.updatePseudo(id, pseudo));
  },

  delete(id: string) {
    return userRepository.delete(id);
  },
};
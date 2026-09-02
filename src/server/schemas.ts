import { z } from "zod";

export const createUserSchema = z.object({
  pseudo: z.string().min(3, "3 caractères minimum").max(30, "30 caractères maximum"),
  email: z.string().email("Email invalide"),
  password: z.string().min(8, "8 caractères minimum").max(100),
});

export const loginSchema = z.object({
  email: z.string().email("Email invalide"),
  password: z.string().min(1),
});

export const updateUserSchema = z.object({
  pseudo: z.string().min(3).max(30),
});

export const createDiscussionSchema = z.object({
  title: z.string().min(1).max(100).optional(),
});

export const updateDiscussionSchema = z.object({
  title: z.string().min(1).max(100),
});

export const createMessageSchema = z.object({
  question: z.string().min(1).max(1000),
  answer: z.any(),
});
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DataLensAI",
  description: "AI-powered data visualization platform",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fr" className="h-full antialiased">
      <body className="flex h-full w-full font-sans">{children}</body>
    </html>
  );
}

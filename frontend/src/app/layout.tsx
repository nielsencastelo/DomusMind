import type { Metadata } from "next";
import "./globals.css";
import { Access } from "@/components/access";
import { AppShell } from "@/components/app-shell";

export const metadata: Metadata = {
  title: "DomusMind",
  description: "Painel do assistente doméstico DomusMind",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt-BR">
      <body>
        <Access><AppShell>{children}</AppShell></Access>
      </body>
    </html>
  );
}

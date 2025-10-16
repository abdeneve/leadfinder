import { Inter } from "next/font/google";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import "../../styles/globals.css";

const inter = Inter({
  subsets: ["latin"],
  display: "swap"
});

export const metadata: Metadata = {
  title: "LeadFinder",
  description: "Interface para buscar e gerenciar leads usando agentes de IA."
};

type RootLayoutProps = {
  children: ReactNode;
};

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="pt-BR" className="dark">
      <body className={inter.className}>
        <div className="mx-auto flex min-h-screen max-w-5xl flex-col px-6 py-12">
          <header className="mb-12 space-y-2">
            <p className="text-sm font-medium uppercase tracking-[0.2em] text-slate-400">
              LeadFinder
            </p>
            <h1 className="text-3xl font-semibold text-slate-100 sm:text-4xl">
              Descubra leads com agentes inteligentes
            </h1>
            <p className="max-w-2xl text-sm text-slate-400">
              Experience pronta para evoluir em um
              painel moderno voltado para prospecção e enriquecimento de leads.
            </p>
          </header>
          <main className="flex-1">{children}</main>
          <footer className="mt-12 border-t border-slate-800 pt-6 text-xs text-slate-500">
            Construído com Next.js 14, Tailwind CSS e TypeScript.
          </footer>
        </div>
      </body>
    </html>
  );
}

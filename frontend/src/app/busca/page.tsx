"use client";

import { useMemo, useState } from "react";
import ApiKeyBanner from "@/components/ApiKeyBanner";
import ResultsTable, { LeadItem } from "@/components/ResultsTable";
import { SearchForm } from "@/components/SearchForm";

const castToLeadItems = (items: unknown[]): LeadItem[] =>
  items.filter((item): item is LeadItem => typeof item === "object" && item !== null);

export default function BuscaPage() {
  const [rawResults, setRawResults] = useState<unknown[]>([]);
  const [hasSearched, setHasSearched] = useState(false);

  const leads = useMemo(() => castToLeadItems(rawResults), [rawResults]);

  return (
    <section className="space-y-10">
      <header className="space-y-2">
        <p className="text-sm font-medium uppercase tracking-[0.2em] text-slate-400">
          Pesquisa
        </p>
        <h1 className="text-3xl font-semibold text-slate-100 sm:text-4xl">
          Encontre leads ideais
        </h1>
        <p className="max-w-2xl text-sm text-slate-400">
          Cadastre sua chave Gemini, defina os filtros desejados e visualize os resultados de maneira estruturada.
        </p>
      </header>

      <ApiKeyBanner />

      <SearchForm
        onResults={(items) => {
          setHasSearched(true);
          setRawResults(items);
        }}
      />

      {leads.length > 0 ? (
        <ResultsTable items={leads} />
      ) : (
        hasSearched && (
          <p className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 text-sm text-slate-400">
            Nenhum lead encontrado para os filtros informados. Ajuste a pesquisa e tente novamente.
          </p>
        )
      )}
    </section>
  );
}

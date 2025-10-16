"use client";

import { useState } from "react";

type SearchFormProps = {
  onResults: (items: unknown[]) => void;
};

type SourceOption = "googlemaps" | "linkedin" | "instagram" | "web";

type SearchResponse = {
  items?: unknown[];
  leads?: unknown[];
};

const SOURCE_OPTIONS: Array<{ value: SourceOption; label: string }> = [
  { value: "googlemaps", label: "Google Maps" },
  { value: "linkedin", label: "LinkedIn" },
  { value: "instagram", label: "Instagram" },
  { value: "web", label: "Web" }
];

const DEFAULT_BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

export function SearchForm({ onResults }: SearchFormProps) {
  const [source, setSource] = useState<SourceOption>("googlemaps");
  const [niche, setNiche] = useState("");
  const [city, setCity] = useState("");
  const [criteria, setCriteria] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);

    const apiKey =
      typeof window !== "undefined"
        ? window.localStorage.getItem("gemini_api_key")
        : null;

    if (!apiKey) {
      setError("Adicione sua chave Gemini antes de pesquisar.");
      return;
    }

    setIsSubmitting(true);

    try {
      const response = await fetch(`${DEFAULT_BACKEND_URL}/api/search`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-GEMINI-API-KEY": apiKey
        },
        body: JSON.stringify({
          source,
          niche: niche.trim(),
          city: city.trim(),
          criteria: criteria.trim(),
          page_size: 20
        })
      });

      if (!response.ok) {
        throw new Error(`Erro ${response.status}`);
      }

      const data: SearchResponse = await response.json();
      const leads = Array.isArray(data.leads)
        ? data.leads
        : Array.isArray(data.items)
          ? data.items
          : [];
      onResults(leads);
    } catch (fetchError) {
      setError(
        fetchError instanceof Error
          ? fetchError.message
          : "Não foi possível completar a pesquisa."
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form
      className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-lg shadow-slate-950/30"
      onSubmit={handleSubmit}
    >
      <div className="grid gap-4 md:grid-cols-2">
        <label className="flex flex-col gap-2 text-sm text-slate-300">
          Fonte
          <select
            value={source}
            onChange={(event) =>
              setSource(event.target.value as SourceOption)
            }
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/40"
          >
            {SOURCE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-2 text-sm text-slate-300">
          Nicho
          <input
            type="text"
            value={niche}
            onChange={(event) => setNiche(event.target.value)}
            placeholder="Ex.: Restaurantes veganos"
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder:text-slate-600 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/40"
          />
        </label>

        <label className="flex flex-col gap-2 text-sm text-slate-300">
          Cidade
          <input
            type="text"
            value={city}
            onChange={(event) => setCity(event.target.value)}
            placeholder="Ex.: São Paulo"
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder:text-slate-600 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/40"
          />
        </label>

        <label className="flex flex-col gap-2 text-sm text-slate-300 md:col-span-2">
          Critério
          <input
            type="text"
            value={criteria}
            onChange={(event) => setCriteria(event.target.value)}
            placeholder="Ex.: Avaliação acima de 4.5"
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 placeholder:text-slate-600 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/40"
          />
        </label>
      </div>

      {error && <p className="text-xs font-medium text-rose-400">{error}</p>}

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex items-center justify-center rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-sky-400 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-300 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
        >
          {isSubmitting ? "Buscando..." : "Buscar leads"}
        </button>
      </div>
    </form>
  );
}

export default SearchForm;

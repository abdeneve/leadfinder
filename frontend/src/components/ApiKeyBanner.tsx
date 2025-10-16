"use client";

import { useEffect, useState } from "react";

const STORAGE_KEY = "gemini_api_key";

export function ApiKeyBanner() {
  const [apiKey, setApiKey] = useState("");
  const [status, setStatus] = useState<"idle" | "saved">("idle");

  useEffect(() => {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (stored) {
      setApiKey(stored);
    }
  }, []);

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    window.localStorage.setItem(STORAGE_KEY, apiKey.trim());
    setStatus("saved");
    window.setTimeout(() => setStatus("idle"), 2000);
  };

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-lg shadow-slate-950/30">
      <header className="mb-4 space-y-1">
        <h2 className="text-lg font-semibold text-slate-100">
          Chave da API Gemini
        </h2>
        <p className="text-xs text-slate-400">
          Sua chave será armazenada apenas neste navegador e enviada como header{" "}
          <code className="rounded bg-slate-800 px-2 py-1 font-mono text-[11px] text-slate-200">
            X-GEMINI-API-KEY
          </code>{" "}
          em cada requisição aos agentes.
        </p>
      </header>

      <form
        className="flex flex-col gap-3 sm:flex-row sm:items-center"
        onSubmit={handleSubmit}
      >
        <label className="flex-1">
          <span className="sr-only">Chave da API Gemini</span>
          <input
            type="password"
            value={apiKey}
            onChange={(event) => {
              setApiKey(event.target.value);
              setStatus("idle");
            }}
            placeholder="Coloque aqui sua chave secreta"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/40"
          />
        </label>
        <button
          type="submit"
          className="inline-flex items-center justify-center rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-sky-400 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-300"
        >
          Salvar
        </button>
      </form>

      {status === "saved" && (
        <p className="mt-3 text-xs font-medium text-emerald-400">
          Chave salva com sucesso!
        </p>
      )}
    </section>
  );
}

export default ApiKeyBanner;

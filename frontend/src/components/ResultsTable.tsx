"use client";

import { useEffect, useMemo, useState } from "react";

export type LeadItem = {
  name?: string | null;
  company?: string | null;
  phone?: string | null;
  whatsapp?: string | null;
  email?: string | null;
  linkedin?: string | null;
  instagram?: string | null;
  website?: string | null;
  site?: string | null;
  source?: string | null;
  source_type?: string | null;
  [key: string]: unknown;
};

type ResultsTableProps = {
  items: LeadItem[];
};

type SortKey =
  | "name"
  | "company"
  | "phone"
  | "whatsapp"
  | "email"
  | "linkedin"
  | "instagram"
  | "site"
  | "source";

const ITEMS_PER_PAGE = 10;

const SOURCE_LABELS: Record<string, string> = {
  googlemaps: "Google Maps",
  maps: "Google Maps",
  linkedin: "LinkedIn",
  instagram: "Instagram",
  web: "Web",
};

const sanitizePhone = (value: string) => value.replace(/\D/g, "");

const normalizeUrl = (value: string) =>
  /^https?:\/\//i.test(value) ? value : `https://${value}`;

const getSourceKey = (item: LeadItem) => {
  const raw = (item.source ?? item.source_type ?? "")
    ?.toString()
    .trim()
    .toLowerCase();
  if (!raw) {
    return "";
  }
  if (raw.includes("map")) {
    return "googlemaps";
  }
  if (raw.includes("linkedin")) {
    return "linkedin";
  }
  if (raw.includes("instagram")) {
    return "instagram";
  }
  if (raw.includes("web")) {
    return "web";
  }
  return raw;
};

const getSourceLabel = (value: string) =>
  SOURCE_LABELS[value] ??
  (value ? value.charAt(0).toUpperCase() + value.slice(1) : "");

const getSortValue = (item: LeadItem, key: SortKey) => {
  switch (key) {
    case "name":
      return (item.name ?? "").toString();
    case "company":
      return (item.company ?? "").toString();
    case "phone":
      return (item.phone ?? "").toString();
    case "whatsapp":
      return (item.whatsapp ?? "").toString();
    case "email":
      return (item.email ?? "").toString();
    case "linkedin":
      return (item.linkedin ?? "").toString();
    case "instagram":
      return (item.instagram ?? "").toString();
    case "site":
      return (item.site ?? item.website ?? "").toString();
    case "source":
      return getSourceLabel(getSourceKey(item));
    default:
      return "";
  }
};

const hasValue = (value?: string | null) => Boolean(value && value.trim());

export function ResultsTable({ items }: ResultsTableProps) {
  const [page, setPage] = useState(0);
  const [sortKey, setSortKey] = useState<SortKey>("name");
  const [sortDirection, setSortDirection] = useState<"asc" | "desc">("asc");
  const [sourceFilter, setSourceFilter] = useState("all");
  const [requireEmail, setRequireEmail] = useState(false);
  const [requirePhone, setRequirePhone] = useState(false);

  useEffect(() => {
    setPage(0);
  }, [items, sourceFilter, requireEmail, requirePhone]);

  const sourceOptions = useMemo(() => {
    const unique = new Set<string>();
    items.forEach((item) => {
      const key = getSourceKey(item);
      if (key) {
        unique.add(key);
      }
    });
    return Array.from(unique)
      .map((value) => ({
        value,
        label: getSourceLabel(value) || "Indefinida",
      }))
      .sort((a, b) => a.label.localeCompare(b.label));
  }, [items]);

  const filteredItems = useMemo(() => {
    return items.filter((item) => {
      const sourceKey = getSourceKey(item);
      if (sourceFilter !== "all" && sourceKey !== sourceFilter) {
        return false;
      }

      if (requireEmail && !hasValue(item.email)) {
        return false;
      }

      if (requirePhone && !hasValue(item.phone)) {
        return false;
      }

      return true;
    });
  }, [items, sourceFilter, requireEmail, requirePhone]);

  const sortedItems = useMemo(() => {
    const copy = [...filteredItems];
    copy.sort((a, b) => {
      const valueA = getSortValue(a, sortKey).toLowerCase();
      const valueB = getSortValue(b, sortKey).toLowerCase();
      const comparison = valueA.localeCompare(valueB, "pt", {
        sensitivity: "base",
      });
      return sortDirection === "asc" ? comparison : -comparison;
    });
    return copy;
  }, [filteredItems, sortKey, sortDirection]);

  const pageCount = Math.max(1, Math.ceil(sortedItems.length / ITEMS_PER_PAGE));

  useEffect(() => {
    const maxPage = Math.max(0, pageCount - 1);
    if (page > maxPage) {
      setPage(maxPage);
    }
  }, [page, pageCount]);

  const startIndex = page * ITEMS_PER_PAGE;
  const currentItems = sortedItems.slice(
    startIndex,
    Math.min(startIndex + ITEMS_PER_PAGE, sortedItems.length)
  );

  const handlePrevious = () => setPage((prev) => Math.max(prev - 1, 0));
  const handleNext = () =>
    setPage((prev) => Math.min(prev + 1, Math.max(0, pageCount - 1)));

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDirection((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDirection("asc");
    }
  };

  const renderExternalLink = (href: string, label?: string) => (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-sky-400 hover:text-sky-300"
    >
      {label ?? href}
    </a>
  );

  const renderValue = (value?: string | null) => value?.trim() || "—";

  const rows = currentItems.map((item, index) => {
    const site = (item.site ?? item.website) as string | null | undefined;
    const phone = item.phone as string | null | undefined;
    const whatsapp = item.whatsapp as string | null | undefined;
    const email = item.email as string | null | undefined;
    const linkedin = item.linkedin as string | null | undefined;
    const instagram = item.instagram as string | null | undefined;
    const sourceKey = getSourceKey(item);
    const sourceLabel = getSourceLabel(sourceKey);

    return (
      <tr
        key={`${item.name ?? "lead"}-${index}`}
        className="border-b border-slate-800 text-sm text-slate-200 last:border-none odd:bg-slate-900/40"
      >
        <td className="px-4 py-3 font-medium text-slate-100">
          {renderValue(item.name as string | null | undefined)}
        </td>
        <td className="px-4 py-3 text-slate-200">
          {renderValue(item.company as string | null | undefined)}
        </td>
        <td className="px-4 py-3">
          {phone ? (
            <a
              href={`tel:${phone}`}
              target="_blank"
              rel="noopener noreferrer"
              className="text-sky-400 hover:text-sky-300"
            >
              {phone}
            </a>
          ) : (
            "—"
          )}
        </td>
        <td className="px-4 py-3">
          {whatsapp
            ? (() => {
                const sanitized = sanitizePhone(whatsapp);
                return sanitized
                  ? renderExternalLink(
                      `https://wa.me/${sanitized}`,
                      whatsapp
                    )
                  : whatsapp;
              })()
            : "—"}
        </td>
        <td className="px-4 py-3">
          {email ? renderExternalLink(`mailto:${email}`, email) : "—"}
        </td>
        <td className="px-4 py-3">
          {linkedin ? renderExternalLink(normalizeUrl(linkedin)) : "—"}
        </td>
        <td className="px-4 py-3">
          {instagram ? renderExternalLink(normalizeUrl(instagram)) : "—"}
        </td>
        <td className="px-4 py-3">
          {site ? renderExternalLink(normalizeUrl(site)) : "—"}
        </td>
        <td className="px-4 py-3 text-slate-400">
          {sourceLabel || renderValue(sourceKey)}
        </td>
      </tr>
    );
  });

  const sortColumns: Array<{ key: SortKey; label: string }> = [
    { key: "name", label: "Nome" },
    { key: "company", label: "Empresa" },
    { key: "phone", label: "Telefone" },
    { key: "whatsapp", label: "WhatsApp" },
    { key: "email", label: "Email" },
    { key: "linkedin", label: "LinkedIn" },
    { key: "instagram", label: "Instagram" },
    { key: "site", label: "Site" },
    { key: "source", label: "Fonte" },
  ];

  const sortIndicator = (key: SortKey) => {
    if (sortKey !== key) {
      return "";
    }
    return sortDirection === "asc" ? " (asc)" : " (desc)";
  };

  const totalFiltered = filteredItems.length;
  const totalItems = items.length;

  return (
    <section className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-lg shadow-slate-950/30">
      <header className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div className="space-y-1">
          <h2 className="text-lg font-semibold text-slate-100">
            Resultados encontrados
          </h2>
          <p className="text-xs text-slate-400">
            Exibindo {currentItems.length} de {totalFiltered} leads filtrados
            {totalFiltered !== totalItems
              ? ` (Total disponíveis: ${totalItems})`
              : ""}.
          </p>
        </div>

        <div className="flex flex-col gap-3 text-xs text-slate-300 md:flex-row md:items-center">
          <label className="flex items-center gap-2">
            <span>Fonte</span>
            <select
              value={sourceFilter}
              onChange={(event) => setSourceFilter(event.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/40"
            >
              <option value="all">Todas as fontes</option>
              {sourceOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>

          <label className="inline-flex items-center gap-2">
            <input
              type="checkbox"
              checked={requireEmail}
              onChange={(event) => setRequireEmail(event.target.checked)}
              className="h-4 w-4 rounded border-slate-600 bg-slate-900 text-sky-500 focus:ring-sky-500"
            />
            <span>Somente com email</span>
          </label>

          <label className="inline-flex items-center gap-2">
            <input
              type="checkbox"
              checked={requirePhone}
              onChange={(event) => setRequirePhone(event.target.checked)}
              className="h-4 w-4 rounded border-slate-600 bg-slate-900 text-sky-500 focus:ring-sky-500"
            />
            <span>Somente com telefone</span>
          </label>
        </div>
      </header>

      {items.length === 0 ? (
        <p className="text-sm text-slate-400">
          Nenhum resultado disponível. Realize uma busca para visualizar leads.
        </p>
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-800">
              <thead>
                <tr className="bg-slate-900 text-left text-xs uppercase tracking-wider text-slate-400">
                  {sortColumns.map((column) => (
                    <th key={column.key} className="px-4 py-3">
                      <button
                        type="button"
                        onClick={() => handleSort(column.key)}
                        className="flex items-center gap-1 text-left font-medium text-slate-300 hover:text-sky-300"
                      >
                        {column.label}
                        <span className="text-[10px] text-slate-500">
                          {sortIndicator(column.key)}
                        </span>
                      </button>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>{rows}</tbody>
            </table>
          </div>

          <footer className="flex items-center justify-between text-xs text-slate-400">
            <span>
              Página {Math.min(page + 1, pageCount)} de {pageCount}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={handlePrevious}
                disabled={page === 0 || sortedItems.length === 0}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold text-slate-200 transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Anterior
              </button>
              <button
                type="button"
                onClick={handleNext}
                disabled={
                  page >= pageCount - 1 || sortedItems.length === 0
                }
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold text-slate-200 transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Próxima
              </button>
            </div>
          </footer>
        </>
      )}
    </section>
  );
}

export default ResultsTable;

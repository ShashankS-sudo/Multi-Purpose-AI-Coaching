"use client";

import { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { SearchInput } from "./Input";

export function DataTable({
  columns = [],
  rows = [],
  pageSize = 6,
  searchKeys = [],
  searchPlaceholder = "Filter records...",
  onRowClick,
  emptyMessage = "No matching records found.",
}) {
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q || !searchKeys.length) return rows;
    return rows.filter((row) =>
      searchKeys.some((k) => String(row[k] ?? "").toLowerCase().includes(q))
    );
  }, [rows, query, searchKeys]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const slice = filtered.slice((safePage - 1) * pageSize, safePage * pageSize);

  return (
    <div className="surface overflow-hidden">
      {searchKeys.length > 0 && (
        <div className="p-3.5 border-b border-[var(--line)] flex flex-wrap items-center justify-between gap-3">
          <SearchInput
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(1);
            }}
            placeholder={searchPlaceholder}
            className="w-full sm:w-64"
          />
          <span className="text-xs text-[var(--ink-soft)]">
            {filtered.length} {filtered.length === 1 ? "record" : "records"}
          </span>
        </div>
      )}

      {slice.length === 0 ? (
        <div className="p-8 text-center text-sm text-[var(--ink-soft)]">{emptyMessage}</div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[var(--line)] bg-[var(--paper)]">
                {columns.map((col) => (
                  <th
                    key={col.key}
                    className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--ink-soft)]"
                  >
                    {col.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--line)]">
              {slice.map((row, idx) => (
                <tr
                  key={row.id != null ? `${String(row.id)}-${idx}` : idx}
                  onClick={() => onRowClick?.(row)}
                  className={`text-sm ${onRowClick ? "hover:bg-[var(--paper)] cursor-pointer transition-colors" : ""}`}
                >
                  {columns.map((col) => (
                    <td key={col.key} className="px-4 py-3 text-[var(--ink)] align-middle">
                      {col.render ? col.render(row) : row[col.key] ?? "—"}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {totalPages > 1 && (
        <div className="px-4 py-2.5 border-t border-[var(--line)] flex items-center justify-between text-xs text-[var(--ink-soft)]">
          <span>
            Page {safePage} of {totalPages}
          </span>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="p-1.5 rounded-md border border-[var(--line)] disabled:opacity-40 hover:bg-[var(--paper)] cursor-pointer"
              aria-label="Previous page"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="p-1.5 rounded-md border border-[var(--line)] disabled:opacity-40 hover:bg-[var(--paper)] cursor-pointer"
              aria-label="Next page"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

"use client";

import Link from "next/link";
import { ChevronRight } from "lucide-react";

export function Tabs({ items = [], activeId, onChange, className = "" }) {
  return (
    <div
      role="tablist"
      className={`inline-flex flex-wrap border border-[var(--ink)] bg-[var(--paper-raised)] ${className}`}
    >
      {items.map((tab) => {
        const active = tab.id === activeId;
        return (
          <button
            key={tab.id}
            role="tab"
            type="button"
            aria-selected={active}
            onClick={() => onChange(tab.id)}
            className={`px-3.5 py-2 text-xs font-medium transition-colors cursor-pointer border-r border-[var(--line)] last:border-r-0 ${
              active
                ? "bg-[var(--ink)] text-white"
                : "text-[var(--ink-soft)] hover:text-[var(--ink)] hover:bg-[var(--paper)]"
            }`}
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}

export function Breadcrumb({ items = [] }) {
  return (
    <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-[var(--ink-soft)] mb-3">
      {items.map((item, idx) => (
        <span key={item.label} className="inline-flex items-center gap-1.5">
          {idx > 0 && <ChevronRight className="w-3.5 h-3.5" />}
          {item.href ? (
            <Link href={item.href} className="hover:text-[var(--ink)] transition-colors">
              {item.label}
            </Link>
          ) : (
            <span className="font-medium text-[var(--ink)]">{item.label}</span>
          )}
        </span>
      ))}
    </nav>
  );
}

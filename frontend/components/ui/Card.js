"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";

export function PageHeader({ title, subtitle, badge, actions, className = "" }) {
  return (
    <div className={`flex flex-wrap items-start justify-between gap-4 pb-5 border-b border-[var(--ink)] ${className}`}>
      <div>
        {badge && <div className="mb-1.5 text-xs font-medium text-[var(--ink-soft)]">{badge}</div>}
        <h1 className="font-display text-2xl sm:text-[32px] font-semibold tracking-tight text-[var(--ink)] leading-tight">
          {title}
        </h1>
        {subtitle && (
          <p className="text-sm text-[var(--ink-soft)] mt-1 max-w-2xl">{subtitle}</p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </div>
  );
}

export function StatCard({ label, value, meta, icon: Icon, toneColor = "var(--accent)" }) {
  return (
    <div className="surface p-4 sm:p-5">
      <div className="flex items-center justify-between gap-2 mb-2">
        <span className="text-xs font-medium text-[var(--ink-soft)]">({label})</span>
        {Icon && <Icon className="w-4 h-4 shrink-0" style={{ color: toneColor }} />}
      </div>
      <div className="font-display text-2xl sm:text-3xl font-semibold tnum text-[var(--ink)]">{value}</div>
      {meta && <div className="text-xs text-[var(--ink-soft)] mt-1">{meta}</div>}
    </div>
  );
}

export function ActivityCard({ title, description, href, icon: Icon, tag, accent = "var(--accent)" }) {
  return (
    <Link
      href={href}
      className="surface p-5 flex flex-col justify-between gap-4 hover:border-[var(--ink)] transition-colors group"
    >
      <div>
        <div className="flex items-center justify-between gap-2 mb-3">
          <span
            className="w-9 h-9 rounded-none inline-flex items-center justify-center"
            style={{ background: "var(--paper)", color: accent, border: "1px solid var(--line)" }}
          >
            {Icon && <Icon className="w-4 h-4" />}
          </span>
          {tag && (
            <span className="text-[11px] font-medium text-[var(--ink-soft)] px-2 py-0.5 rounded-none bg-[var(--paper)] border border-[var(--line)]">
              ({tag})
            </span>
          )}
        </div>
        <h3 className="text-sm font-semibold text-[var(--ink)] group-hover:text-[var(--accent)] transition-colors">
          {title}
        </h3>
        <p className="text-xs text-[var(--ink-soft)] mt-1 leading-relaxed">{description}</p>
      </div>
      <div className="inline-flex items-center gap-1 text-xs font-medium" style={{ color: accent }}>
        Open module <ArrowRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5" />
      </div>
    </Link>
  );
}

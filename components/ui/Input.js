"use client";

import { useState } from "react";
import { Eye, EyeOff, Search } from "lucide-react";

const FIELD_BASE =
  "w-full rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--paper-raised)] text-[var(--ink)] text-sm px-3 py-2 focus:outline-none focus:border-[var(--brand-orange)] focus:ring-2 focus:ring-[var(--brand-orange-soft)] transition-colors disabled:opacity-60";

export function Input({
  label,
  error,
  hint,
  id,
  className = "",
  ...props
}) {
  return (
    <div className={className}>
      {label && (
        <label htmlFor={id} className="block text-xs font-medium text-[var(--ink)] mb-1.5">
          {label}
        </label>
      )}
      <input id={id} className={`${FIELD_BASE} ${error ? "border-[var(--danger)]" : ""}`} {...props} />
      {hint && !error && <p className="text-xs text-[var(--ink-soft)] mt-1">{hint}</p>}
      {error && <p role="alert" className="text-xs text-[var(--danger)] mt-1">{error}</p>}
    </div>
  );
}

export function PasswordInput({ label = "Password", error, id, className = "", ...props }) {
  const [visible, setVisible] = useState(false);
  return (
    <div className={className}>
      {label && (
        <label htmlFor={id} className="block text-xs font-medium text-[var(--ink)] mb-1.5">
          {label}
        </label>
      )}
      <div className="relative">
        <input
          id={id}
          type={visible ? "text" : "password"}
          className={`${FIELD_BASE} pr-10 ${error ? "border-[var(--danger)]" : ""}`}
          {...props}
        />
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          aria-label={visible ? "Hide password" : "Show password"}
          className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--ink-soft)] hover:text-[var(--ink)] cursor-pointer p-1"
        >
          {visible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
        </button>
      </div>
      {error && <p role="alert" className="text-xs text-[var(--danger)] mt-1">{error}</p>}
    </div>
  );
}

export function Select({ label, error, id, children, className = "", ...props }) {
  return (
    <div className={className}>
      {label && (
        <label htmlFor={id} className="block text-xs font-medium text-[var(--ink)] mb-1.5">
          {label}
        </label>
      )}
      <select id={id} className={FIELD_BASE} {...props}>
        {children}
      </select>
      {error && <p role="alert" className="text-xs text-[var(--danger)] mt-1">{error}</p>}
    </div>
  );
}

export function Textarea({ label, error, id, className = "", ...props }) {
  return (
    <div className={className}>
      {label && (
        <label htmlFor={id} className="block text-xs font-medium text-[var(--ink)] mb-1.5">
          {label}
        </label>
      )}
      <textarea id={id} className={FIELD_BASE} {...props} />
      {error && <p role="alert" className="text-xs text-[var(--danger)] mt-1">{error}</p>}
    </div>
  );
}

export function SearchInput({ value, onChange, placeholder = "Search...", className = "" }) {
  return (
    <div className={`relative ${className}`}>
      <Search className="w-4 h-4 text-[var(--ink-soft)] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
      <input
        type="search"
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        className={`${FIELD_BASE} pl-9 h-9`}
      />
    </div>
  );
}

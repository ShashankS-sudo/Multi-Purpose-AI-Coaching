"use client";

import { Loader2 } from "lucide-react";

const VARIANTS = {
  primary:
    "bg-[var(--accent)] text-white hover:brightness-95 border border-transparent shadow-xs",
  brand:
    "bg-[var(--accent)] text-white hover:brightness-95 border border-transparent shadow-xs",
  secondary:
    "bg-[var(--paper-raised)] text-[var(--ink)] border border-[var(--line)] hover:bg-[var(--paper)]",
  tertiary:
    "bg-transparent text-[var(--ink-soft)] hover:text-[var(--ink)] hover:bg-[var(--paper)] border border-transparent",
  destructive:
    "bg-[var(--danger)] text-white hover:brightness-95 border border-transparent",
  subtle:
    "bg-[var(--accent-soft)] text-[var(--accent)] border border-transparent hover:brightness-95",
};

const SIZES = {
  sm: "h-8 px-3 text-xs gap-1.5",
  md: "h-9 px-4 text-sm gap-2",
  lg: "h-11 px-5 text-sm gap-2",
};

export function Button({
  children,
  variant = "primary",
  size = "md",
  loading = false,
  disabled = false,
  className = "",
  type = "button",
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`tap-target focus-ring inline-flex items-center justify-center font-medium rounded-[var(--radius-md)] transition-all duration-150 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed active:scale-[0.99] ${VARIANTS[variant] || VARIANTS.primary} ${SIZES[size] || SIZES.md} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="w-4 h-4 animate-spin shrink-0" />}
      {children}
    </button>
  );
}

export function IconButton({
  children,
  label,
  variant = "secondary",
  className = "",
  ...props
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={`tap-target focus-ring inline-flex items-center justify-center w-9 h-9 rounded-[var(--radius-md)] transition-colors cursor-pointer ${VARIANTS[variant] || VARIANTS.secondary} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

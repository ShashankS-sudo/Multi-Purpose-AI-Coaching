"use client";

import { CheckCircle2, AlertTriangle, Info, ShieldAlert } from "lucide-react";

const TONES = {
  neutral: {
    bg: "var(--paper)",
    text: "var(--ink-soft)",
    border: "var(--line)",
    Icon: Info,
  },
  accent: {
    bg: "var(--accent-soft)",
    text: "var(--accent)",
    border: "transparent",
    Icon: Info,
  },
  brand: {
    bg: "var(--brand-orange-soft)",
    text: "#B85D05",
    border: "var(--brand-orange-border)",
    Icon: Info,
  },
  success: {
    bg: "var(--signal-soft)",
    text: "var(--signal)",
    border: "transparent",
    Icon: CheckCircle2,
  },
  warning: {
    bg: "#FEF3C7",
    text: "#92400E",
    border: "#FDE68A",
    Icon: AlertTriangle,
  },
  danger: {
    bg: "var(--danger-soft)",
    text: "var(--danger)",
    border: "transparent",
    Icon: ShieldAlert,
  },
};

export function Badge({ children, tone = "neutral", showIcon = false, className = "" }) {
  const cfg = TONES[tone] || TONES.neutral;
  const Icon = cfg.Icon;
  return (
    <span
      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium border ${className}`}
      style={{ background: cfg.bg, color: cfg.text, borderColor: cfg.border }}
    >
      {showIcon && <Icon className="w-3 h-3 shrink-0" />}
      {children}
    </span>
  );
}

export function UserAvatar({ name = "Learner", size = 32 }) {
  const initials = String(name)
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("") || "V";

  return (
    <span
      className="inline-flex items-center justify-center rounded-full font-semibold text-xs shrink-0"
      style={{
        width: size,
        height: size,
        background: "var(--accent-soft)",
        color: "var(--accent)",
        border: "1px solid var(--line)",
      }}
      aria-hidden="true"
    >
      {initials}
    </span>
  );
}

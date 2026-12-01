"use client";

export function ProgressBar({ value = 0, label, showValue = true, color = "var(--accent)", className = "" }) {
  const pct = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div className={className}>
      {(label || showValue) && (
        <div className="flex items-center justify-between text-xs mb-1.5">
          {label && <span className="text-[var(--ink-soft)]">{label}</span>}
          {showValue && <span className="font-semibold text-[var(--ink)]">{pct}%</span>}
        </div>
      )}
      <div className="h-2 rounded-full bg-[var(--paper)] border border-[var(--line)] overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-300"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
    </div>
  );
}

export function ProgressRing({
  value = 0,
  size = 112,
  stroke = 9,
  color = "var(--accent)",
  label,
  displayText,
}) {
  const numVal = typeof value === "number" ? Math.max(0, Math.min(100, value)) : 65;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const offset = c - (numVal / 100) * c;

  return (
    <div className="inline-flex flex-col items-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke="var(--line)"
            strokeWidth={stroke}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke={color}
            strokeWidth={stroke}
            strokeDasharray={c}
            strokeDashoffset={offset}
            strokeLinecap="round"
            className="transition-all duration-500"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="font-display text-xl font-bold text-[var(--ink)]">
            {displayText ?? (typeof value === "number" ? `${numVal}%` : value)}
          </span>
        </div>
      </div>
      {label && <span className="text-xs font-medium text-[var(--ink-soft)] mt-2">{label}</span>}
    </div>
  );
}

export function MasteryBarChart({ items = [], color = "var(--accent)" }) {
  if (!items.length) return null;
  return (
    <div className="space-y-3">
      {items.map((item, idx) => (
        <div key={item.id || `${item.label}_${idx}`}>
          <div className="flex items-center justify-between text-xs mb-1">
            <span className="font-medium text-[var(--ink)] truncate pr-2">{item.label}</span>
            <span className="text-[var(--ink-soft)] font-mono shrink-0">{item.value}%</span>
          </div>
          <div className="h-2 rounded-full bg-[var(--paper)] overflow-hidden">
            <div
              className="h-full rounded-full transition-all duration-300"
              style={{ width: `${Math.max(4, Math.min(100, item.value))}%`, background: color }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

// components/brand/VidhwanLogo.js
// Faithful geometric rendering of the Vidhwan Labs V-circuit emblem:
// - Stylized V-shaped circuit symbol
// - 7 circuit nodes
// - 6 connecting circuit paths
// - 1 upward progression arrow
// - Supports compact symbol-only and full wordmark ("Vidhwan Labs") variants

export function VidhwanMark({ size = 32, darkSurface = false, className = "" }) {
  const bgFill = darkSurface ? "#0B0E14" : "#0B0E14";
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <rect width="64" height="64" rx="14" fill={bgFill} />

      {/* 6 connecting circuit paths */}
      <path
        d="M15 16 L24 34 L32 50 M49 16 L40 34 L32 50 M15 16 L24 18 M49 16 L40 18"
        stroke="#EE7E0E"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Upward progression arrow from inner V */}
      <path
        d="M32 39 L32 13 M25.5 19.5 L32 13 L38.5 19.5"
        stroke="#EE7E0E"
        strokeWidth="3.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* 7 circuit nodes */}
      <circle cx="15" cy="16" r="3.4" fill="#0B0E14" stroke="#EE7E0E" strokeWidth="2.5" />
      <circle cx="24" cy="18" r="2.8" fill="#EE7E0E" />
      <circle cx="24" cy="34" r="3.1" fill="#0B0E14" stroke="#EE7E0E" strokeWidth="2.4" />
      <circle cx="32" cy="50" r="3.6" fill="#EE7E0E" />
      <circle cx="40" cy="34" r="3.1" fill="#0B0E14" stroke="#EE7E0E" strokeWidth="2.4" />
      <circle cx="40" cy="18" r="2.8" fill="#EE7E0E" />
      <circle cx="49" cy="16" r="3.4" fill="#0B0E14" stroke="#EE7E0E" strokeWidth="2.5" />
    </svg>
  );
}

export function VidhwanLogo({
  variant = "wordmark",
  theme = "light",
  size = 34,
  showProductOnly = false,
  iconOnly = false,
  className = "",
}) {
  const isDark = theme === "dark";
  return (
    <span className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <VidhwanMark size={size} darkSurface={isDark} />
      {variant === "wordmark" && !iconOnly && (
        <span className="inline-flex flex-col leading-none">
          <span
            className="font-display font-bold tracking-tight"
            style={{
              fontSize: Math.max(15, Math.round(size * 0.5)),
              color: isDark ? "#FFFFFF" : "var(--ink)",
            }}
          >
            Vidwan
            {!showProductOnly && (
              <span style={{ color: "#EE7E0E" }} className="ml-1 font-semibold">
                Labs
              </span>
            )}
          </span>
        </span>
      )}
    </span>
  );
}

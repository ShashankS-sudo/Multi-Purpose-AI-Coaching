// components/brand/VidhwanLogo.js
// Clean typographic brand identifier ("Vidhwan Labs") reserving structured space
// until the final visual logo artwork is supplied.

export function VidhwanMark() {
  return null;
}

export function VidhwanLogo({
  theme = "light",
  size = 32,
  className = "",
}) {
  const isDark = theme === "dark";
  const fontSize = Math.max(14, Math.min(20, Math.round(size * 0.52)));

  return (
    <span
      className={`inline-flex items-center select-none whitespace-nowrap leading-none ${className}`}
      style={{ minHeight: Math.min(34, size) }}
    >
      <span
        className="font-display font-semibold tracking-tight"
        style={{
          fontSize,
          color: isDark ? "#FFFFFF" : "var(--ink)",
        }}
      >
        Vidhwan{" "}
        <span
          style={{
            color: isDark ? "#E5EFF8" : "var(--accent)",
          }}
        >
          Labs
        </span>
      </span>
    </span>
  );
}

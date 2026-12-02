"use client";

import { useEffect, useRef, useState } from "react";

const FONT_5X7 = {
  A: ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
  C: ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
  D: ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
  E: ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
  G: ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
  H: ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
  I: ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
  L: ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
  N: ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
  O: ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
  P: ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
  R: ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
  S: ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
  T: ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
  V: ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
  W: ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
};

const WORDS = [
  { text: "VIDHWAN", code: "01", caption: "Structured AI learning and guided placement practice" },
  { text: "LEARN", code: "02", caption: "CS core fundamentals, aptitude drills & CBSE Maths revision" },
  { text: "PRACTISE", code: "03", caption: "Hands-on coding challenges paired with progressive hints" },
  { text: "PROGRESS", code: "04", caption: "Measured topic mastery built from your real attempts" },
];

const SPARK_COLORS = ["#2876B9", "#159C87", "#4A6FA0", "#5FA8A0"];

function buildCells(word, padCols = 2, padRows = 1) {
  const chars = word.split("");
  const glyphW = 5;
  const gap = 1;
  const totalCols = padCols * 2 + chars.length * glyphW + (chars.length - 1) * gap;
  const totalRows = padRows * 2 + 7;
  const cells = [];
  chars.forEach((ch, ci) => {
    const bmp = FONT_5X7[ch] || FONT_5X7.I;
    const baseX = padCols + ci * (glyphW + gap);
    for (let r = 0; r < 7; r++) {
      for (let c = 0; c < glyphW; c++) {
        if (bmp[r][c] === "1") {
          cells.push({ x: baseX + c, y: padRows + r });
        }
      }
    }
  });
  return { totalCols, totalRows, cells };
}

export default function HeroPixelCanvas() {
  const canvasRef = useRef(null);
  const [wordIdx, setWordIdx] = useState(0);
  const wordIdxRef = useRef(0);
  const pointerRef = useRef({ x: -9999, y: -9999 });
  const particlesRef = useRef([]);
  const morphStartRef = useRef(0);
  const selectWordRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    let rafId = 0;
    let cssW = 0;
    let cssH = 0;
    let dpr = 1;

    function rebuildParticles(idx, initial = false) {
      const target = buildCells(WORDS[idx].text);
      const old = particlesRef.current;
      const count = Math.max(old.length, target.cells.length);
      const next = [];
      for (let i = 0; i < count; i++) {
        const dst = target.cells[i % target.cells.length];
        const src = initial
          ? { x: (i * 13) % target.totalCols, y: (i * 5) % target.totalRows }
          : old[i % old.length] || dst;
        const isSpark = !initial && i % 6 === 0;
        next.push({
          sx: src.x,
          sy: src.y,
          tx: dst.x,
          ty: dst.y,
          x: initial ? dst.x : src.x,
          y: initial ? dst.y : src.y,
          vx: 0,
          vy: 0,
          delay: (dst.x / target.totalCols) * 240,
          color: isSpark ? SPARK_COLORS[i % SPARK_COLORS.length] : "#13263D",
          sparkle: isSpark,
        });
      }
      particlesRef.current = next;
      morphStartRef.current = performance.now();
    }

    function sizeCanvas() {
      const rect = canvas.getBoundingClientRect();
      cssW = Math.max(280, Math.floor(rect.width));
      const layout = buildCells(WORDS[wordIdxRef.current].text);
      const cellW = cssW / layout.totalCols;
      const cellH = cellW * (cssW >= 768 ? 1.0 : 1.12);
      cssH = Math.max(108, Math.round(cellH * layout.totalRows));
      dpr = Math.min(2, window.devicePixelRatio || 1);
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
      canvas.style.height = `${cssH}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function drawFrame(now) {
      const layout = buildCells(WORDS[wordIdxRef.current].text);
      const cellW = cssW / layout.totalCols;
      const cellH = cssH / layout.totalRows;
      const elapsed = now - morphStartRef.current;
      const morphDur = 720;

      ctx.fillStyle = "#F1F5F9";
      ctx.fillRect(0, 0, cssW, cssH);

      // Clean geometric coordinate grid
      ctx.strokeStyle = "#DBE3EA";
      ctx.lineWidth = 0.75;
      for (let gx = 0; gx <= layout.totalCols; gx++) {
        const x = Math.round(gx * cellW) + 0.5;
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, cssH);
        ctx.stroke();
      }
      for (let gy = 0; gy <= layout.totalRows; gy++) {
        const y = Math.round(gy * cellH) + 0.5;
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(cssW, y);
        ctx.stroke();
      }

      const pointer = pointerRef.current;
      const repelRadius = cellW * 3.1;

      for (let i = 0; i < particlesRef.current.length; i++) {
        const p = particlesRef.current[i];
        const t = reducedMotion ? 1 : Math.min(1, Math.max(0, (elapsed - p.delay) / morphDur));
        const ease = 1 - Math.pow(1 - t, 3);
        const baseX = p.sx + (p.tx - p.sx) * ease;
        const baseY = p.sy + (p.ty - p.sy) * ease;

        let targetDx = 0;
        let targetDy = 0;
        if (!reducedMotion && pointer.x > -5000) {
          const px = (baseX + 0.5) * cellW;
          const py = (baseY + 0.5) * cellH;
          const dx = px - pointer.x;
          const dy = py - pointer.y;
          const dist = Math.hypot(dx, dy);
          if (dist > 0.01 && dist < repelRadius) {
            const push = (1 - dist / repelRadius) * 1.35;
            targetDx = (dx / dist) * push;
            targetDy = (dy / dist) * push;
          }
        }

        p.vx = (p.vx + (targetDx - (p.x - baseX)) * 0.14) * 0.78;
        p.vy = (p.vy + (targetDy - (p.y - baseY)) * 0.14) * 0.78;
        p.x = reducedMotion ? p.tx : baseX + (p.x - baseX) + p.vx;
        p.y = reducedMotion ? p.ty : baseY + (p.y - baseY) + p.vy;

        const settled =
          reducedMotion || (t >= 1 && pointer.x < -5000 && Math.abs(p.vx) < 0.01 && Math.abs(p.vy) < 0.01);
        const drawX = settled ? p.tx : p.x;
        const drawY = settled ? p.ty : p.y;

        ctx.fillStyle = p.sparkle && elapsed < 540 ? p.color : "#13263D";
        const x0 = Math.round(drawX * cellW);
        const y0 = Math.round(drawY * cellH);
        const x1 = Math.round((drawX + 1) * cellW);
        const y1 = Math.round((drawY + 1) * cellH);
        ctx.fillRect(x0, y0, Math.max(1, x1 - x0), Math.max(1, y1 - y0));
      }

      if (!reducedMotion) {
        rafId = requestAnimationFrame(drawFrame);
      }
    }

    function switchToIndex(nextIdx) {
      const normalized = ((nextIdx % WORDS.length) + WORDS.length) % WORDS.length;
      wordIdxRef.current = normalized;
      setWordIdx(normalized);
      sizeCanvas();
      rebuildParticles(normalized, false);
      if (reducedMotion) drawFrame(performance.now());
    }

    selectWordRef.current = switchToIndex;
    sizeCanvas();
    rebuildParticles(0, true);
    rafId = requestAnimationFrame(drawFrame);

    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => {
      sizeCanvas();
      if (reducedMotion) drawFrame(performance.now());
    }) : null;
    if (ro) ro.observe(canvas);

    const onResize = () => {
      sizeCanvas();
      if (reducedMotion) drawFrame(performance.now());
    };
    window.addEventListener("resize", onResize);

    const cycleInterval = reducedMotion
      ? null
      : window.setInterval(() => {
          switchToIndex(wordIdxRef.current + 1);
        }, 4200);

    return () => {
      cancelAnimationFrame(rafId);
      if (ro) ro.disconnect();
      window.removeEventListener("resize", onResize);
      if (cycleInterval) clearInterval(cycleInterval);
    };
  }, []);

  return (
    <figure className="border border-[var(--ink)] bg-[var(--paper-raised)]">
      {/* Pixel Matrix Canvas */}
      <canvas
        ref={canvasRef}
        onClick={() => selectWordRef.current?.(wordIdxRef.current + 1)}
        onMouseMove={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          pointerRef.current = { x: e.clientX - rect.left, y: e.clientY - rect.top };
        }}
        onMouseLeave={() => {
          pointerRef.current = { x: -9999, y: -9999 };
        }}
        className="w-full block cursor-pointer select-none"
        aria-label="Interactive Vidhwan matrix graphic"
      />

      {/* Restrained Caption & Mode Switcher Strip */}
      <figcaption className="px-3 sm:px-4 py-2.5 border-t border-[var(--line)] flex flex-wrap items-center justify-between gap-3 text-xs text-[var(--ink-soft)] bg-[var(--paper-raised)]">
        <span className="text-[var(--ink)] font-medium">{WORDS[wordIdx].caption}</span>

        <div className="flex flex-wrap items-center gap-1" role="group" aria-label="Matrix focus selector">
          {WORDS.map((w, idx) => {
            const active = wordIdx === idx;
            return (
              <button
                key={w.text}
                type="button"
                onClick={() => selectWordRef.current?.(idx)}
                className={`px-2 py-0.5 text-[11px] font-medium tnum border transition-colors cursor-pointer ${
                  active
                    ? "bg-[var(--ink)] text-white border-[var(--ink)]"
                    : "bg-[var(--paper)] text-[var(--ink-soft)] border-[var(--line)] hover:border-[var(--ink)] hover:text-[var(--ink)]"
                }`}
              >
                {w.code} {w.text}
              </button>
            );
          })}
        </div>
      </figcaption>
    </figure>
  );
}

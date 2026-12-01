"use client";

import { useEffect, useState } from "react";

/**
 * Mandatory 6-Phase Vidhwan Labs Circuit Introduction Animation:
 * Phase 1: Black canvas (0 -> 180ms)
 * Phase 2: 7 circuit nodes illuminate sequentially (180ms -> 880ms)
 * Phase 3: 6 circuit paths draw progressively via stroke-dashoffset (880ms -> 2080ms)
 * Phase 4: Upward progression arrow rises ONLY after all 6 paths connect (2120ms -> 2600ms)
 * Phase 5: Vidhwan Labs wordmark appears cleanly (2650ms -> 3100ms)
 * Phase 6: Smooth transition fade out into homepage (3300ms -> 3750ms)
 */

const NODES = [
  { id: 1, cx: 28, cy: 26, r: 4.5, solid: false, delay: 180 },
  { id: 2, cx: 45, cy: 30, r: 3.6, solid: true, delay: 280 },
  { id: 3, cx: 44, cy: 58, r: 4.1, solid: false, delay: 380 },
  { id: 4, cx: 60, cy: 88, r: 5.0, solid: true, delay: 480 },
  { id: 5, cx: 76, cy: 58, r: 4.1, solid: false, delay: 580 },
  { id: 6, cx: 75, cy: 30, r: 3.6, solid: true, delay: 680 },
  { id: 7, cx: 92, cy: 26, r: 4.5, solid: false, delay: 780 },
];

const PATHS = [
  { id: 1, d: "M28 26 L45 30", delay: 880 },
  { id: 2, d: "M92 26 L75 30", delay: 1050 },
  { id: 3, d: "M28 26 L44 58", delay: 1220 },
  { id: 4, d: "M92 26 L76 58", delay: 1390 },
  { id: 5, d: "M44 58 L60 88", delay: 1580 },
  { id: 6, d: "M76 58 L60 88", delay: 1760 },
];

export default function LogoIntro({ onComplete }) {
  const [phase, setPhase] = useState("checking");

  useEffect(() => {
    if (typeof window === "undefined") return;
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
    const seen = window.sessionStorage.getItem("vidhwan_intro_seen") === "1";

    if (reduced || seen) {
      setPhase("done");
      onComplete?.();
      return;
    }

    setPhase("playing");
    const tFade = setTimeout(() => setPhase("settling"), 3200);
    const tDone = setTimeout(() => {
      window.sessionStorage.setItem("vidhwan_intro_seen", "1");
      setPhase("done");
      onComplete?.();
    }, 3700);

    return () => {
      clearTimeout(tFade);
      clearTimeout(tDone);
    };
  }, [onComplete]);

  function skip() {
    if (typeof window !== "undefined") {
      window.sessionStorage.setItem("vidhwan_intro_seen", "1");
    }
    setPhase("done");
    onComplete?.();
  }

  if (phase === "checking" || phase === "done") return null;

  return (
    <div
      role="dialog"
      aria-label="Vidhwan Labs Brand Introduction"
      className="fixed inset-0 z-[100] flex flex-col items-center justify-center px-6 transition-opacity duration-500"
      style={{
        backgroundColor: "#0B0E14",
        opacity: phase === "settling" ? 0 : 1,
        pointerEvents: phase === "settling" ? "none" : "auto",
      }}
    >
      <div className="flex flex-col items-center">
        <svg
          width="120"
          height="112"
          viewBox="0 0 120 112"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <defs>
            <filter id="vidhwan-glow" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation="2.2" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Phase 3: Six connecting circuit paths (progressive draw) */}
          {PATHS.map((p) => (
            <path
              key={p.id}
              d={p.d}
              stroke="#EE7E0E"
              strokeWidth="3.2"
              strokeLinecap="round"
              pathLength="100"
              strokeDasharray="100"
              strokeDashoffset="100"
              style={{
                opacity: 0,
                animation: `vPathDraw 280ms cubic-bezier(0.22, 1, 0.36, 1) ${p.delay}ms forwards`,
              }}
            />
          ))}

          {/* Phase 4: Upward progression arrow (strictly AFTER all 6 paths finish ~2040ms) */}
          <g
            filter="url(#vidhwan-glow)"
            style={{
              opacity: 0,
              animation: "vArrowRise 460ms cubic-bezier(0.22, 1, 0.36, 1) 2120ms forwards",
            }}
          >
            <path
              d="M60 69 L60 21 M49 32 L60 21 L71 32"
              stroke="#EE7E0E"
              strokeWidth="4"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </g>

          {/* Phase 2: Seven circuit nodes appear first */}
          {NODES.map((n) => (
            <circle
              key={n.id}
              cx={n.cx}
              cy={n.cy}
              r={n.r}
              fill={n.solid ? "#EE7E0E" : "#0B0E14"}
              stroke="#EE7E0E"
              strokeWidth={n.solid ? "0" : "3"}
              style={{
                opacity: 0,
                transformOrigin: `${n.cx}px ${n.cy}px`,
                animation: `vNodeAppear 240ms cubic-bezier(0.22, 1, 0.36, 1) ${n.delay}ms forwards`,
              }}
            />
          ))}
        </svg>

        {/* Phase 5: Vidhwan Labs wordmark appears after arrow settles */}
        <div
          className="mt-4 text-center"
          style={{
            opacity: 0,
            animation: "vWordmarkReveal 420ms ease-out 2640ms forwards",
          }}
        >
          <div className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-white">
            Vidhwan <span style={{ color: "#EE7E0E" }}>Labs</span>
          </div>
          <div className="text-[11px] uppercase tracking-[0.22em] text-slate-400 mt-1.5">
            Learn · Practise · Progress
          </div>
        </div>
      </div>

      <button
        type="button"
        onClick={skip}
        className="mt-10 text-xs font-medium text-slate-400 hover:text-white px-3 py-1.5 rounded-md border border-slate-800 hover:border-slate-600 transition cursor-pointer focus-ring"
      >
        Skip intro
      </button>
    </div>
  );
}

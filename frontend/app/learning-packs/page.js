"use client";

import Link from "next/link";
import { ArrowRight, Check } from "lucide-react";
import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import { PACKS, SAFETY_PROFILES } from "@/config/packs";
import { useApp } from "@/components/layout/AppProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

export default function LearningPacksPage() {
  const { switchPack } = useApp();
  const packs = Object.values(PACKS);

  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <MarketingNav />
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-12 space-y-8">
        <div>
          <Badge tone="accent" className="mb-3">Pack Architecture</Badge>
          <h1 className="font-display text-3xl sm:text-4xl font-bold text-[var(--ink)]">
            Learning Packs &amp; Guardrail Profiles
          </h1>
          <p className="text-sm text-[var(--ink-soft)] mt-2 max-w-2xl">
            Every pack shares the same core components and spacing rules while dynamically switching accents, scoring language, activities, and privacy constraints.
          </p>
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          {packs.map((pack) => {
            const safety = SAFETY_PROFILES[pack.safety_profile];
            const isGuardrail = pack.status === "design_guardrail_only";
            return (
              <div
                key={pack.pack_id}
                className="surface p-6 flex flex-col justify-between gap-6"
                style={{ borderTop: `4px solid ${pack.accent_color}` }}
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className="text-xs font-semibold px-2.5 py-0.5 rounded-full"
                      style={{ background: pack.accent_soft, color: pack.accent_color }}
                    >
                      {pack.badge_text} · v{pack.version}
                    </span>
                    <span className="text-xs font-mono text-[var(--ink-soft)]">{pack.accent_color}</span>
                  </div>
                  <h2 className="font-display text-xl font-bold text-[var(--ink)]">
                    {pack.display_name}
                  </h2>
                  <p className="text-sm text-[var(--ink-soft)] leading-relaxed">{pack.short_description}</p>

                  <div className="pt-3 border-t border-[var(--line)] space-y-1.5 text-xs text-[var(--ink-soft)]">
                    <div className="flex items-center gap-2">
                      <Check className="w-3.5 h-3.5 text-[var(--signal)]" />
                      <span>Metric: <strong className="text-[var(--ink)]">{pack.labels.score_name}</strong></span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Check className="w-3.5 h-3.5 text-[var(--signal)]" />
                      <span>Safety Profile: <strong className="text-[var(--ink)]">{safety?.label}</strong></span>
                    </div>
                    {pack.activities.length > 0 && (
                      <div className="flex items-center gap-2">
                        <Check className="w-3.5 h-3.5 text-[var(--signal)]" />
                        <span>Modules: {pack.activities.join(", ")}</span>
                      </div>
                    )}
                  </div>
                </div>

                {!isGuardrail ? (
                  <div className="flex flex-wrap gap-2.5">
                    <Link href="/dashboard" onClick={() => switchPack(pack.pack_id)}>
                      <Button size="sm" style={{ background: pack.accent_color, color: "#FFFFFF" }}>
                        Activate {pack.display_name} <ArrowRight className="w-3.5 h-3.5" />
                      </Button>
                    </Link>
                    <Link href="/register">
                      <Button variant="secondary" size="sm">Create Account</Button>
                    </Link>
                  </div>
                ) : (
                  <Badge tone="neutral">Design blueprint only — non-scored reflection reference</Badge>
                )}
              </div>
            );
          })}
        </div>
      </main>
      <MarketingFooter />
    </div>
  );
}

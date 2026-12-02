"use client";

import Link from "next/link";
import { ArrowUpRight, Layers } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { useApp } from "@/components/layout/AppProvider";
import { RUNNABLE_PACKS, isRouteSupportedForPack } from "@/config/packs";

export default function PackBoundaryCard({
  routePath,
  moduleTitle,
  description,
}) {
  const { activePack, switchPack, notify } = useApp();
  const eligiblePacks = RUNNABLE_PACKS.filter((p) =>
    isRouteSupportedForPack(p.pack_id, routePath)
  );
  const homeModuleHref =
    activePack.pack_id === "adult_english" ? "/practice" : "/dashboard";
  const homeModuleLabel =
    activePack.pack_id === "adult_english"
      ? "Open Adult English Practice"
      : `Return to ${activePack.display_name} Dashboard`;

  return (
    <div className="space-y-6">
      <PageHeader
        badge={<Badge tone="neutral">Package Boundary · {activePack.display_name}</Badge>}
        title={moduleTitle}
        subtitle={`This module is outside the active ${activePack.display_name} package.`}
      />

      <div
        className="surface-strong p-6 sm:p-8 max-w-3xl space-y-5"
        style={{ borderTop: `3px solid ${activePack.accent_color}` }}
      >
        <div className="flex items-start gap-4">
          <span
            className="w-10 h-10 border grid place-items-center shrink-0"
            style={{
              background: activePack.accent_soft,
              borderColor: activePack.accent_color,
              color: activePack.accent_color,
            }}
          >
            <Layers className="w-5 h-5" />
          </span>
          <div className="space-y-1.5">
            <div
              className="text-[11px] font-semibold uppercase tracking-wider"
              style={{ color: activePack.accent_color }}
            >
              {activePack.display_name} Package Active
            </div>
            <h2 className="text-lg font-semibold text-[var(--ink)]">
              {moduleTitle} is not included in {activePack.display_name}
            </h2>
            <p className="text-xs sm:text-sm text-[var(--ink-soft)] leading-relaxed">
              {description}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 pt-2 border-t border-[var(--line)]">
          {eligiblePacks.map((pack) => (
            <Button
              key={pack.pack_id}
              variant={pack.pack_id === "placement_engineering" ? "primary" : "secondary"}
              size="sm"
              onClick={() => {
                switchPack(pack.pack_id);
                notify(`Switched to ${pack.display_name}`, "success");
              }}
            >
              <span>Switch to {pack.display_name}</span>
            </Button>
          ))}
          <Link
            href={homeModuleHref}
            className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold hover:underline ml-auto"
            style={{ color: activePack.accent_color }}
          >
            {homeModuleLabel} <ArrowUpRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
}

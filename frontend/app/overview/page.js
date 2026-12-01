import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import { PlatformIntroduction, HowVidhwanWorks, InteractiveInterfacePreview, TrustAndCTASection } from "@/components/marketing/HomeSections";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

export default function OverviewPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <MarketingNav />
      <main className="flex-1">
        <section className="py-14 bg-[var(--paper-raised)] border-b border-[var(--line)]">
          <div className="max-w-5xl mx-auto px-4 sm:px-6 space-y-4">
            <Badge tone="brand">Platform Overview</Badge>
            <h1 className="font-display text-3xl sm:text-5xl font-bold text-[var(--ink)]">
              Built as one unified system, configured per audience.
            </h1>
            <p className="text-base text-[var(--ink-soft)] max-w-2xl leading-relaxed">
              Vidhwan combines deterministic server grading, multi-language Sarvam AI support, isolated code execution, and role-based workflows across one maintainable Next.js + FastAPI + PostgreSQL platform.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link href="/dashboard">
                <Button variant="brand">Open Student Workspace <ArrowRight className="w-4 h-4" /></Button>
              </Link>
              <Link href="/learning-packs">
                <Button variant="secondary">Inspect Learning Packs</Button>
              </Link>
            </div>
          </div>
        </section>
        <PlatformIntroduction />
        <HowVidhwanWorks />
        <InteractiveInterfacePreview />
        <TrustAndCTASection />
      </main>
      <MarketingFooter />
    </div>
  );
}

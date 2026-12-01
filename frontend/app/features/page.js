import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import { KeyCapabilitiesSection, AICoachingAndAnalyticsSection, TrustAndCTASection } from "@/components/marketing/HomeSections";
import { Badge } from "@/components/ui/Badge";

export default function FeaturesPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <MarketingNav />
      <main className="flex-1">
        <section className="py-12 bg-[var(--paper-raised)] border-b border-[var(--line)]">
          <div className="max-w-5xl mx-auto px-4 sm:px-6 space-y-3">
            <Badge tone="brand">Platform Capabilities</Badge>
            <h1 className="font-display text-3xl sm:text-4xl font-bold text-[var(--ink)]">
              Tools built for deliberate practice
            </h1>
            <p className="text-sm text-[var(--ink-soft)] max-w-2xl">
              Deterministic MCQ evaluation, isolated coding test runners, bilingual voice lessons, rubric-scored mock interviews, and ATS resume diagnostics.
            </p>
          </div>
        </section>
        <KeyCapabilitiesSection />
        <AICoachingAndAnalyticsSection />
        <TrustAndCTASection />
      </main>
      <MarketingFooter />
    </div>
  );
}

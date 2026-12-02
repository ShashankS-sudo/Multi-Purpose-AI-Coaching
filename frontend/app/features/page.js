"use client";

import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import { HowVidhwanWorks, InteractiveInterfacePreview, TrustAndCTASection } from "@/components/marketing/HomeSections";
import { Badge } from "@/components/ui/Badge";

export default function FeaturesPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <MarketingNav />
      <main className="flex-1">
        <section className="py-12 bg-[var(--paper-raised)] border-b border-[var(--ink)]">
          <div className="max-w-5xl mx-auto px-4 sm:px-6 space-y-3">
            <Badge tone="accent">Platform Capabilities</Badge>
            <h1 className="font-display text-3xl sm:text-4xl font-bold text-[var(--ink)]">
              Tools built for deliberate practice
            </h1>
            <p className="text-sm text-[var(--ink-soft)] max-w-2xl">
              Verified MCQ banks, isolated coding sandboxes, bilingual speaking coaching in English, Hindi, and Kannada, rubric-scored interviews, and ATS resume reviews.
            </p>
          </div>
        </section>
        <HowVidhwanWorks />
        <InteractiveInterfacePreview />
        <TrustAndCTASection />
      </main>
      <MarketingFooter />
    </div>
  );
}

"use client";

import LogoIntro from "@/components/brand/LogoIntro";
import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import {
  AICoachingAndAnalyticsSection,
  HeroBanner,
  HowVidhwanWorks,
  InteractiveInterfacePreview,
  KeyCapabilitiesSection,
  LearningPacksShowcase,
  PlatformIntroduction,
  TrustAndCTASection,
} from "@/components/marketing/HomeSections";

export default function HomePage() {
  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <LogoIntro />
      <MarketingNav darkHero />
      <main className="flex-1">
        <HeroBanner />
        <PlatformIntroduction />
        <LearningPacksShowcase />
        <HowVidhwanWorks />
        <KeyCapabilitiesSection />
        <AICoachingAndAnalyticsSection />
        <InteractiveInterfacePreview />
        <TrustAndCTASection />
      </main>
      <MarketingFooter />
    </div>
  );
}

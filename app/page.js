"use client";

import LogoIntro from "@/components/brand/LogoIntro";
import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import {
  HeroBanner,
  HowVidhwanWorks,
  InteractiveInterfacePreview,
  LearningPacksShowcase,
  PlatformIntroduction,
  TrustAndCTASection,
} from "@/components/marketing/HomeSections";

export default function HomePage() {
  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <LogoIntro />
      <MarketingNav />
      <main className="flex-1">
        <HeroBanner />
        <PlatformIntroduction />
        <LearningPacksShowcase />
        <HowVidhwanWorks />
        <InteractiveInterfacePreview />
        <TrustAndCTASection />
      </main>
      <MarketingFooter />
    </div>
  );
}

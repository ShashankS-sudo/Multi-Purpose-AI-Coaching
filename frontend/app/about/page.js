import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

export default function AboutPage() {
  const values = [
    { title: "Intelligence with Transparency", body: "Learners always see how scores are computed—never opaque black-box promises or fabricated test results." },
    { title: "Precision & Safety", body: "School learners are protected under DPDP Act 2023 minor-safe defaults with strict topic scoping and guardian consent." },
    { title: "Accessible Across India", body: "Mapped to 36 Indian States/UTs and 11 regional languages via Sarvam AI, plus low-bandwidth mode for slower connections." },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <MarketingNav />
      <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-12 space-y-10">
        <div className="surface p-6 sm:p-10 space-y-5">
          <VidhwanLogo size={40} />
          <Badge tone="brand">About Vidhwan</Badge>
          <h1 className="font-display text-3xl sm:text-4xl font-bold text-[var(--ink)]">
            Empowering purposeful learning through structured coaching technology.
          </h1>
          <p className="text-sm sm:text-base text-[var(--ink-soft)] leading-relaxed max-w-3xl">
            Vidhwan Labs builds intelligent learning and coaching software helping engineering candidates, CBSE Class 9–10 students, and adult English learners move forward step-by-step with confidence.
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-5">
          {values.map((v) => (
            <div key={v.title} className="surface p-5 space-y-2">
              <h2 className="text-sm font-semibold text-[var(--ink)]">{v.title}</h2>
              <p className="text-xs text-[var(--ink-soft)] leading-relaxed">{v.body}</p>
            </div>
          ))}
        </div>

        <div className="flex gap-3">
          <Link href="/register">
            <Button variant="brand">Get Started <ArrowRight className="w-4 h-4" /></Button>
          </Link>
          <Link href="/contact">
            <Button variant="secondary">Contact Us</Button>
          </Link>
        </div>
      </main>
      <MarketingFooter />
    </div>
  );
}

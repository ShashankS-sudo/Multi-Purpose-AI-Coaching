import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import { Badge } from "@/components/ui/Badge";

export default function TermsPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <MarketingNav />
      <main className="flex-1 max-w-3xl w-full mx-auto px-4 sm:px-6 py-12 space-y-6">
        <Badge tone="neutral">Service Terms</Badge>
        <h1 className="font-display text-3xl font-bold text-[var(--ink)]">Terms of Service</h1>
        <div className="surface p-6 space-y-4 text-sm text-[var(--ink-soft)] leading-relaxed">
          <p>
            <strong className="text-[var(--ink)]">1. Indicator Disclaimer:</strong> Readiness scores, fluency levels, and syllabus mastery metrics are study indicators computed from recorded practice attempts—not employment or examination guarantees.
          </p>
          <p>
            <strong className="text-[var(--ink)]">2. Sandbox Fair Use:</strong> Code submissions run inside isolated execution sandboxes subject to CPU and time caps.
          </p>
          <p>
            <strong className="text-[var(--ink)]">3. Account &amp; Data Deletion:</strong> Learners and guardians may request session clearance or deletion from Profile Settings at any time.
          </p>
        </div>
      </main>
      <MarketingFooter />
    </div>
  );
}

import { MarketingNav, MarketingFooter } from "@/components/layout/MarketingChrome";
import { Badge } from "@/components/ui/Badge";

export default function PrivacyPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)]">
      <MarketingNav />
      <main className="flex-1 max-w-3xl w-full mx-auto px-4 sm:px-6 py-12 space-y-6">
        <Badge tone="success" showIcon>DPDP Act 2023 Aligned</Badge>
        <h1 className="font-display text-3xl font-bold text-[var(--ink)]">Privacy Policy</h1>
        <div className="surface p-6 space-y-4 text-sm text-[var(--ink-soft)] leading-relaxed">
          <p>
            <strong className="text-[var(--ink)]">1. Purpose Limitation:</strong> Learner details, assessment attempts, coding runs, and language preferences are stored solely to compute mastery and deliver coaching plans.
          </p>
          <p>
            <strong className="text-[var(--ink)]">2. Minor Learner Safeguards:</strong> Accounts under the School Revision pack enforce verified guardian consent, zero public leaderboards, and strict subject-only AI tutoring.
          </p>
          <p>
            <strong className="text-[var(--ink)]">3. Resume &amp; Upload Controls:</strong> Uploaded resume PDFs are processed explicitly on request and can be downloaded or deleted anytime from Profile &amp; Resume controls.
          </p>
        </div>
      </main>
      <MarketingFooter />
    </div>
  );
}

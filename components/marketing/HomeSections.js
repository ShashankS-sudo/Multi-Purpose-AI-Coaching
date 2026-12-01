"use client";

import { useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BrainCircuit,
  Code2,
  Languages,
  ShieldCheck,
  MessagesSquare,
  FileText,
  CheckCircle2,
  TrendingUp,
  Lock,
  Sparkles,
  Play,
  Layers,
} from "lucide-react";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { PACKS, RUNNABLE_PACKS, SAFETY_PROFILES } from "@/config/packs";
import { useApp } from "@/components/layout/AppProvider";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";

const HERO_PREVIEWS = {
  placement_engineering: {
    scopeMetric: "760+",
    scopeLabel: "Seeded items & tasks",
    subtitle: "CS MCQs · Aptitude · Coding · Interview",
    tracks: [
      { id: "cs", label: "CS Core (DSA, DAA, OS, DBMS, CN, OOP)", detail: "400 MCQs" },
      { id: "apt", label: "Quant, Logical & Verbal Aptitude", detail: "300 Qs" },
      { id: "coding", label: "Python, Java, C & C++ Sandbox", detail: "60 Problems" },
      { id: "interview", label: "Mock Interviews & Resume Review", detail: "AI Rubrics" },
    ],
    nextTitle: "Sign in to start Placement Engineering diagnostics",
    nextHref: "/login",
  },
  school_revision: {
    scopeMetric: "60",
    scopeLabel: "CBSE practice questions",
    subtitle: "Class 9–10 Maths curriculum · Teacher analytics",
    tracks: [
      { id: "quad", label: "Quadratic Equations & Polynomials", detail: "Guided steps" },
      { id: "trig", label: "Trigonometry & Identities", detail: "Concept checks" },
      { id: "tri", label: "Triangles & Geometry", detail: "Adaptive hints" },
      { id: "stat", label: "Statistics & Probability", detail: "Unit tests" },
    ],
    nextTitle: "Sign in to open School Revision workspace",
    nextHref: "/login",
  },
  adult_english: {
    scopeMetric: "11",
    scopeLabel: "Indian languages active",
    subtitle: "Sarvam AI bilingual explanations & voice practice",
    tracks: [
      { id: "lessons", label: "Everyday Communication Scenarios", detail: "12 Lessons" },
      { id: "vocab", label: "Practical Vocabulary Deck", detail: "150 Words" },
      { id: "speech", label: "Pronunciation & Clarity Evaluation", detail: "Voice turns" },
      { id: "bridge", label: "Regional Language Phrase Bridge", detail: "en-IN + 11" },
    ],
    nextTitle: "Sign in to practise Adult English modules",
    nextHref: "/login",
  },
};

export function HeroBanner() {
  const { switchPack } = useApp();
  const [packId, setPackId] = useState("placement_engineering");
  const pack = PACKS[packId] || PACKS.placement_engineering;
  const data = HERO_PREVIEWS[packId] || HERO_PREVIEWS.placement_engineering;

  return (
    <section
      className="relative overflow-hidden border-b border-white/10"
      style={{ backgroundColor: "#142D43", color: "#FFFFFF" }}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-24 pb-16 sm:pt-36 sm:pb-24 grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
        <div className="lg:col-span-6 space-y-6 min-w-0">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-[#69BBA9]/35 bg-[#69BBA9]/10 text-xs font-medium text-[#A9D7CE]">
            <span className="w-1.5 h-1.5 rounded-full bg-[#69BBA9]" />
            Vidhwan Labs Learning &amp; Coaching Platform
          </div>

          <h1 className="font-display text-3xl sm:text-5xl font-bold tracking-tight text-white leading-[1.12]">
            Learn with purpose.{" "}
            <span style={{ color: "#82B7B2" }}>Practise with intelligence.</span>{" "}
            Progress with Vidhwan.
          </h1>

          <p className="text-base sm:text-lg text-[#B9C7D2] leading-relaxed max-w-xl">
            Vidhwan brings structured learning, intelligent practice, and personalized AI
            coaching together in one platform designed to help you move forward with
            confidence.
          </p>

          <div className="flex flex-wrap gap-3 pt-1">
            <Link href="/register">
              <Button variant="primary" size="lg">
                Get Started <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
            <Link href="/overview">
              <Button
                variant="secondary"
                size="lg"
                className="!bg-[#1B3B56] !text-white !border-white/20 hover:!border-white/40"
              >
                Explore Platform
              </Button>
            </Link>
          </div>

          <div className="grid grid-cols-3 gap-4 pt-4 border-t border-slate-800/90 max-w-md text-xs text-slate-400">
            <div>
              <div className="font-display text-lg font-bold text-white">760+</div>
              <div>Verified MCQs</div>
            </div>
            <div>
              <div className="font-display text-lg font-bold text-white">60</div>
              <div>Coding Problems</div>
            </div>
            <div>
              <div className="font-display text-lg font-bold text-white">11</div>
              <div>Indian Languages</div>
            </div>
          </div>
        </div>

        {/* Live Product Preview */}
        <div className="lg:col-span-6 min-w-0">
          <div
            className="rounded-[var(--radius-lg)] border border-white/15 p-4 sm:p-6 shadow-2xl min-w-0"
            style={{ backgroundColor: "#19364E" }}
          >
            <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-white/10">
              <VidhwanLogo theme="dark" size={26} showProductOnly />
              <div className="flex flex-wrap gap-1.5">
                {RUNNABLE_PACKS.map((p) => {
                  const active = p.pack_id === packId;
                  return (
                    <button
                      key={p.pack_id}
                      type="button"
                      onClick={() => {
                        setPackId(p.pack_id);
                        switchPack(p.pack_id);
                      }}
                      className="px-2.5 py-1 rounded-md text-xs font-medium transition-colors cursor-pointer"
                      style={{
                        background: active ? p.accent_color : "rgba(255,255,255,0.08)",
                        color: active ? "#FFFFFF" : "#CBD5E1",
                      }}
                    >
                      {p.badge_text}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="grid sm:grid-cols-[150px_1fr] gap-5 items-center py-5">
              <div className="flex flex-col items-center justify-center p-4 rounded-[var(--radius-md)] bg-[#142D43] border border-white/15">
                <div className="text-[11px] text-[#A4B8C5] mb-1">Curriculum Scope</div>
                <div className="font-display text-3xl font-bold" style={{ color: "#A9D7CE" }}>
                  {data.scopeMetric}
                </div>
                <div className="text-[11px] text-[#A4B8C5] mt-1 text-center">{data.scopeLabel}</div>
              </div>

              <div className="space-y-2.5 min-w-0">
                {data.tracks.map((t) => (
                  <div
                    key={t.id}
                    className="flex items-center justify-between gap-3 px-3 py-2 rounded-[var(--radius-sm)] bg-[#142D43] border border-white/10 text-xs min-w-0"
                  >
                    <span className="text-slate-100 truncate min-w-0">{t.label}</span>
                    <span className="font-mono text-[11px] shrink-0 text-[#82B7B2]">
                      {t.detail}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <Link
              href={data.nextHref}
              onClick={() => switchPack(pack.pack_id)}
              className="flex items-center justify-between gap-3 p-3.5 rounded-[var(--radius-md)] bg-[#142D43] border border-white/15 hover:border-[#69BBA9]/70 transition-colors"
            >
              <div className="flex items-center gap-3 min-w-0">
                <span className="w-8 h-8 rounded-md bg-[#69BBA9]/15 text-[#82B7B2] inline-flex items-center justify-center shrink-0">
                  <Play className="w-3.5 h-3.5" />
                </span>
                <div className="min-w-0">
                  <div className="text-[10px] uppercase tracking-wider text-[#A4B8C5]">
                    Recommended Next Step
                  </div>
                  <div className="text-xs font-medium text-white truncate">{data.nextTitle}</div>
                </div>
              </div>
              <ArrowRight className="w-4 h-4 text-[#82B7B2] shrink-0" />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}

export function PlatformIntroduction() {
  const pillars = [
    {
      title: "Structured Roadmaps",
      body: "Every learner begins with a diagnostic check and receives a daily schedule sized to their available minutes.",
      icon: Layers,
    },
    {
      title: "Deterministic Assessment",
      body: "Objective MCQs and coding test suites are verified strictly on PostgreSQL & sandbox runners—never guessed by an LLM.",
      icon: CheckCircle2,
    },
    {
      title: "Context-Aware AI Coaching",
      body: "Socratic coding hints, rubric interviews, regional-language explanations, and scope-locked school tutoring.",
      icon: Sparkles,
    },
  ];
  return (
    <section className="py-16 sm:py-20 bg-[var(--paper-raised)] border-b border-[var(--line)]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6">
        <div className="max-w-2xl mb-10">
          <Badge tone="brand" className="mb-3">Platform Philosophy</Badge>
          <h2 className="font-display text-2xl sm:text-4xl font-bold text-[var(--ink)]">
            One coherent coaching engine. Tailored to every audience.
          </h2>
          <p className="text-sm sm:text-base text-[var(--ink-soft)] mt-3 leading-relaxed">
            Instead of shipping fragmented tools, Vidhwan unifies workspace navigation,
            assessment grading, and safety rules under pack manifests while adapting accents,
            vocabulary, and coaching prompts automatically.
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-5">
          {pillars.map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="surface p-6">
                <div className="w-10 h-10 rounded-[var(--radius-md)] bg-[var(--accent-soft)] border border-[var(--line)] flex items-center justify-center text-[var(--accent)] mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-base font-semibold text-[var(--ink)]">{item.title}</h3>
                <p className="text-sm text-[var(--ink-soft)] mt-2 leading-relaxed">{item.body}</p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

export function LearningPacksShowcase() {
  const { switchPack } = useApp();
  const list = Object.values(PACKS);

  return (
    <section className="py-16 sm:py-20 bg-[var(--paper)] border-b border-[var(--line)]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6">
        <div className="flex flex-wrap items-end justify-between gap-4 mb-10">
          <div>
            <Badge tone="accent" className="mb-3">Configurable Learning Packs</Badge>
            <h2 className="font-display text-2xl sm:text-4xl font-bold text-[var(--ink)]">
              Dedicated experiences on shared foundations
            </h2>
          </div>
          <Link href="/learning-packs">
            <Button variant="secondary" size="sm">
              Compare all packs <ArrowRight className="w-3.5 h-3.5" />
            </Button>
          </Link>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {list.map((p) => {
            const isGuardrail = p.status === "design_guardrail_only";
            const safety = SAFETY_PROFILES[p.safety_profile];
            return (
              <div
                key={p.pack_id}
                className="surface p-5 flex flex-col justify-between gap-5"
                style={{ borderTop: `3px solid ${p.accent_color}` }}
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <span
                      className="text-xs font-semibold px-2.5 py-0.5 rounded-full"
                      style={{ background: p.accent_soft, color: p.accent_color }}
                    >
                      {p.badge_text}
                    </span>
                    <span className="text-[11px] text-[var(--ink-soft)]">
                      {isGuardrail ? "Reference" : "Active"}
                    </span>
                  </div>
                  <h3 className="font-display text-lg font-bold text-[var(--ink)]">
                    {p.display_name}
                  </h3>
                  <p className="text-xs text-[var(--ink-soft)] mt-2 leading-relaxed">
                    {p.short_description}
                  </p>
                </div>

                <div className="pt-3 border-t border-[var(--line)] space-y-2.5">
                  <div className="text-[11px] text-[var(--ink-soft)]">
                    Safety: <span className="font-medium text-[var(--ink)]">{safety?.label}</span>
                  </div>
                  {!isGuardrail ? (
                    <Link
                      href="/dashboard"
                      onClick={() => switchPack(p.pack_id)}
                      className="inline-flex items-center gap-1 text-xs font-semibold hover:underline"
                      style={{ color: p.accent_color }}
                    >
                      Launch {p.display_name} <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                  ) : (
                    <span className="text-[11px] text-[var(--ink-soft)]">
                      Non-punitive escalation pattern
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

export function HowVidhwanWorks() {
  const steps = [
    { num: "01", title: "Select Track & Locale", body: "Choose Placement, CBSE School Revision, or Adult English along with your Indian State and regional bridge language." },
    { num: "02", title: "Calibrate Baseline", body: "Take a fast diagnostic across CS subjects, Aptitude, CBSE Maths, or CEFR English to map starting mastery." },
    { num: "03", title: "Practise Daily", body: "Complete 10–60 minute mixes of verified MCQs, sandboxed coding problems, bilingual voice drills, and mock interviews." },
    { num: "04", title: "Review & Advance", body: "Track genuine skill mastery trends, get step-by-step explanations, and refine resumes without superficial noise." },
  ];

  return (
    <section className="py-16 sm:py-20 bg-[var(--paper-raised)] border-b border-[var(--line)]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6">
        <div className="max-w-2xl mb-10">
          <Badge tone="neutral" className="mb-3">How Vidhwan Works</Badge>
          <h2 className="font-display text-2xl sm:text-4xl font-bold text-[var(--ink)]">
            A closed loop built for steady capability growth
          </h2>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {steps.map((s) => (
            <div key={s.num} className="surface p-5">
              <div className="font-mono text-xs font-bold text-[var(--signal)] mb-3">{s.num}</div>
              <h3 className="text-base font-semibold text-[var(--ink)]">{s.title}</h3>
              <p className="text-xs text-[var(--ink-soft)] mt-2 leading-relaxed">{s.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export function KeyCapabilitiesSection() {
  const caps = [
    { icon: BrainCircuit, title: "400 CS MCQs & 300 Aptitude", desc: "DSA, DAA, OOP, CN, OS, DBMS, System Design, and COA with difficulty filters and instant explanations.", href: "/aptitude" },
    { icon: Code2, title: "Isolated Coding Runner", desc: "Python, Java, C++, and C execution via backend sandbox with sample & hidden test reporting and Socratic hints.", href: "/coding" },
    { icon: Languages, title: "Sarvam AI Regional Bridge", desc: "Learn English directly or bridged through 11 Indian languages mapped to 36 States and Union Territories.", href: "/practice" },
    { icon: MessagesSquare, title: "Mock Interviews & Role-Play", desc: "Multi-turn technical and workplace conversations scored cleanly against structured 0–5 rubrics.", href: "/interview" },
    { icon: FileText, title: "ATS Resume Intelligence", desc: "Upload PDF resumes and compare skills and project signals directly against target job descriptions.", href: "/resume" },
    { icon: ShieldCheck, title: "School Minor-Safe Tutor", desc: "Guardian-consented Class 9–10 CBSE Maths revision with strict off-topic refusal and zero peer rankings.", href: "/coach" },
  ];

  return (
    <section className="py-16 sm:py-20 bg-[var(--paper)] border-b border-[var(--line)]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6">
        <div className="flex flex-wrap items-end justify-between gap-4 mb-10">
          <div>
            <Badge tone="brand" className="mb-3">Key Capabilities</Badge>
            <h2 className="font-display text-2xl sm:text-4xl font-bold text-[var(--ink)]">
              Every module wired to live backend services
            </h2>
          </div>
          <Link href="/features">
            <Button variant="secondary" size="sm">View all features</Button>
          </Link>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {caps.map((c) => {
            const Icon = c.icon;
            return (
              <Link
                key={c.title}
                href={c.href}
                className="surface p-5 hover:border-[var(--accent)] transition-colors group"
              >
                <div className="w-9 h-9 rounded-[var(--radius-md)] bg-[var(--accent-soft)] border border-[var(--line)] flex items-center justify-center text-[var(--accent)] group-hover:text-[var(--signal)] mb-3.5 transition-colors">
                  <Icon className="w-4 h-4" />
                </div>
                <h3 className="text-sm font-semibold text-[var(--ink)]">{c.title}</h3>
                <p className="text-xs text-[var(--ink-soft)] mt-1.5 leading-relaxed">{c.desc}</p>
              </Link>
            );
          })}
        </div>
      </div>
    </section>
  );
}

export function AICoachingAndAnalyticsSection() {
  return (
    <section className="py-16 sm:py-20 bg-[var(--paper-raised)] border-b border-[var(--line)]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 grid lg:grid-cols-2 gap-8 items-stretch">
        {/* Section 6: AI Coaching Showcase */}
        <div className="surface p-6 sm:p-8 flex flex-col justify-between">
          <div>
            <Badge tone="brand" className="mb-3">AI Coaching Showcase</Badge>
            <h3 className="font-display text-xl sm:text-2xl font-bold text-[var(--ink)]">
              Guided coaching grounded in context
            </h3>
            <p className="text-sm text-[var(--ink-soft)] mt-2 leading-relaxed">
              Instead of open-ended distraction, Vidhwan AI Coach constrains prompts to your active track—giving Socratic coding nudges, CBSE-only derivations, or polite English corrections.
            </p>

            <div className="mt-5 space-y-2.5 text-xs">
              <div className="p-3 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)]">
                <span className="font-semibold text-[var(--ink)]">Learner:</span> Help me optimize Two Sum from O(n²) without giving away full code.
              </div>
              <div className="p-3 rounded-[var(--radius-md)] bg-[var(--accent-soft)] text-[var(--ink)]">
                <span className="font-semibold text-[var(--accent)]">Vidhwan Coach:</span> As you scan each element <code className="font-mono">x</code>, think about what complement <code className="font-mono">target - x</code> you need to recall in O(1) time. Which structure supports instant value-to-index lookup?
              </div>
            </div>
          </div>

          <div className="pt-5">
            <Link href="/coach">
              <Button variant="secondary" size="sm">Open AI Coach <ArrowRight className="w-3.5 h-3.5" /></Button>
            </Link>
          </div>
        </div>

        {/* Section 7: Learning & Progress Analytics */}
        <div className="surface p-6 sm:p-8 flex flex-col justify-between">
          <div>
            <Badge tone="success" showIcon className="mb-3">Learning &amp; Progress Analytics</Badge>
            <h3 className="font-display text-xl sm:text-2xl font-bold text-[var(--ink)]">
              Transparent skill confidence, never dark patterns
            </h3>
            <p className="text-sm text-[var(--ink-soft)] mt-2 leading-relaxed">
              Inspect weighted readiness, per-subject attempt volume, and confidence levels without punitive streak resets or public class shaming.
            </p>

            <div className="mt-6 p-4 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] space-y-2.5">
              <div className="flex items-center justify-between text-xs font-semibold text-[var(--ink)]">
                <span>Live Telemetry Sync</span>
                <span className="text-[11px] text-[var(--accent)]">PostgreSQL + FastAPI</span>
              </div>
              <p className="text-xs text-[var(--ink-soft)] leading-relaxed">
                Sign in to view your actual readiness score, per-subject attempt volume, active days, and adaptive study recommendations computed directly from your submissions.
              </p>
            </div>
          </div>

          <div className="pt-5">
            <Link href="/dashboard">
              <Button variant="primary" size="sm">Inspect Live Dashboard <TrendingUp className="w-3.5 h-3.5" /></Button>
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}

export function InteractiveInterfacePreview() {
  const [tab, setTab] = useState("coding");
  const tabs = [
    { id: "coding", label: "Coding Workspace" },
    { id: "quiz", label: "CS & Aptitude Bank" },
    { id: "voice", label: "Regional English Bridge" },
  ];

  return (
    <section className="py-16 sm:py-20 bg-[var(--paper)] border-b border-[var(--line)]">
      <div className="max-w-5xl mx-auto px-4 sm:px-6">
        <div className="text-center max-w-2xl mx-auto mb-8">
          <Badge tone="neutral" className="mb-3">Product Interface Preview</Badge>
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-[var(--ink)]">
            Built for focus across every workflow
          </h2>
        </div>

        <div className="surface p-5 sm:p-6">
          <div className="flex flex-wrap gap-2 pb-4 border-b border-[var(--line)] mb-5">
            {tabs.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setTab(t.id)}
                className={`px-3.5 py-1.5 rounded-md text-xs font-semibold transition-colors cursor-pointer ${
                  tab === t.id
                    ? "bg-[var(--accent)] text-white"
                    : "bg-[var(--paper)] text-[var(--ink-soft)] hover:text-[var(--ink)]"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          {tab === "coding" && (
            <div className="grid md:grid-cols-2 gap-4 text-xs">
              <div className="p-4 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] space-y-2">
                <div className="font-semibold text-[var(--ink)]">Two Sum · Medium</div>
                <p className="text-[var(--ink-soft)]">
                  Given an array of integers and a target, return indices of two numbers adding up to target. Executes on isolated Python/Java/C/C++ runners.
                </p>
                <div className="font-mono text-[11px] bg-white p-2.5 rounded border border-[var(--line)]">
                  Sample Output: PASS (Case 1) · Runtime: 36ms
                </div>
              </div>
              <pre className="p-4 rounded-[var(--radius-md)] bg-[#15283A] text-[#D8E3EB] font-mono overflow-x-auto leading-relaxed">
{`def two_sum(nums, target):
    seen = {}
    for i, val in enumerate(nums):
        if target - val in seen:
            return [seen[target - val], i]
        seen[val] = i`}
              </pre>
            </div>
          )}

          {tab === "quiz" && (
            <div className="grid sm:grid-cols-4 gap-3 text-xs">
              {["DSA (50)", "DAA (50)", "OOP (50)", "Networks (50)", "OS (50)", "DBMS (50)", "Sys Design (50)", "COA (50)"].map((s) => (
                <div key={s} className="p-3 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] font-medium text-[var(--ink)]">
                  {s}
                </div>
              ))}
            </div>
          )}

          {tab === "voice" && (
            <div className="p-4 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] text-xs space-y-2">
              <div className="font-semibold text-[var(--ink)]">Karnataka → ಕನ್ನಡ (Kannada Bridge · Sarvam AI)</div>
              <p className="text-[var(--ink-soft)]">
                Speak or write in your regional language to get Simple Everyday English and Polite Workplace English responses with optional Bulbul TTS playback.
              </p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

export function TrustAndCTASection() {
  const items = [
    { icon: Lock, title: "DPDP Act 2023 Guardrails", body: "Explicit guardian consent for school learners, strict PII minimization, and zero open unmoderated minor chat." },
    { icon: ShieldCheck, title: "Server-Verified Isolation", body: "Answers and code tests are evaluated strictly on backend servers; secrets never touch client bundles." },
    { icon: CheckCircle2, title: "Role-Based Access Control", body: "Student, Teacher/Coach, and Institutional Admin routes respect strict role & tenant isolation." },
  ];

  return (
    <>
      <section className="py-16 bg-[var(--paper-raised)] border-b border-[var(--line)]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl mb-8">
            <Badge tone="success" showIcon className="mb-3">Trust &amp; Security</Badge>
            <h2 className="font-display text-2xl sm:text-3xl font-bold text-[var(--ink)]">
              Designed responsibly for students, schools, and institutions
            </h2>
          </div>
          <div className="grid md:grid-cols-3 gap-5">
            {items.map((it) => {
              const Icon = it.icon;
              return (
                <div key={it.title} className="surface p-5">
                  <Icon className="w-5 h-5 text-[var(--signal)] mb-3" />
                  <h3 className="text-sm font-semibold text-[var(--ink)]">{it.title}</h3>
                  <p className="text-xs text-[var(--ink-soft)] mt-1.5 leading-relaxed">{it.body}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <section className="py-16 sm:py-20" style={{ background: "#142D43", color: "#FFFFFF" }}>
        <div className="max-w-3xl mx-auto px-4 sm:px-6 text-center space-y-5">
          <div className="inline-flex justify-center">
            <VidhwanLogo theme="dark" size={38} />
          </div>
          <h2 className="font-display text-3xl sm:text-4xl font-bold">
            Start building measurable skill mastery today.
          </h2>
          <p className="text-sm sm:text-base text-[#B9C7D2]">
            Onboard in under 3 minutes across Placement Engineering, CBSE School Revision, or Regional-Bridge Spoken English.
          </p>
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            <Link href="/register">
              <Button variant="primary" size="lg">
                Create Free Account <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
            <Link href="/dashboard">
              <Button variant="secondary" size="lg" className="!bg-[#1B3B56] !text-white !border-white/20">
                Explore Student Workspace
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}

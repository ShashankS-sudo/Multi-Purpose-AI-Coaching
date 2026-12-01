"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, ArrowUpRight, Plus, Minus } from "lucide-react";
import HeroPixelCanvas from "@/components/marketing/HeroPixelCanvas";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { PACKS, SAFETY_PROFILES } from "@/config/packs";
import { useApp } from "@/components/layout/AppProvider";
import { Button } from "@/components/ui/Button";

const PROGRAMME_COLUMNS = [
  {
    num: "01",
    title: "Placement Engineering",
    meta: "Track #2876B9 · Undergraduate & Final Year",
    items: [
      { id: "dsa", code: "CS-01", title: "400 CS Core MCQs (DSA, DAA, OS, DBMS, CN, OOP)", meta: "Adaptive Quiz · Step-by-Step Hints", href: "/aptitude", hoverBg: "#2876B9", hoverFg: "#FFFFFF" },
      { id: "apt", code: "AP-02", title: "300 Quant, Logical & Verbal Aptitude Drills", meta: "Timed Mode · Accuracy Breakdown", href: "/aptitude", hoverBg: "#2876B9", hoverFg: "#FFFFFF" },
      { id: "code", code: "CD-03", title: "60 Coding Tasks in Python, Java, C & C++", meta: "Isolated Server Runner · Socratic Hints", href: "/coding", hoverBg: "#2876B9", hoverFg: "#FFFFFF" },
      { id: "int", code: "IN-04", title: "Technical Mock Interviews & Resume Intelligence", meta: "0–5 Rubric Scoring · ATS Check", href: "/interview", hoverBg: "#2876B9", hoverFg: "#FFFFFF" },
    ],
  },
  {
    num: "02",
    title: "School Revision",
    meta: "Track #159C87 · CBSE Class 9–10 · Minor-Safe",
    items: [
      { id: "math", code: "SC-01", title: "60 Verified CBSE Class 9–10 Maths Problems", meta: "Quadratics · Trigonometry · Geometry", href: "/aptitude", hoverBg: "#159C87", hoverFg: "#FFFFFF" },
      { id: "les", code: "SC-02", title: "12 Micro-Lessons with Guided Step Breakdown", meta: "Multilingual Support · Zero Pressure", href: "/practice", hoverBg: "#159C87", hoverFg: "#FFFFFF" },
      { id: "saf", code: "SC-03", title: "Minor-Safe AI Doubt Tutor (Strictly Scoped)", meta: "Academic Guardrails · Off-Topic Refusal", href: "/coach", hoverBg: "#159C87", hoverFg: "#FFFFFF" },
      { id: "tch", code: "SC-04", title: "Teacher Class Gap & Cohort Overview", meta: "Live PostgreSQL Topic Analytics", href: "/admin", hoverBg: "#159C87", hoverFg: "#FFFFFF" },
    ],
  },
  {
    num: "03",
    title: "Adult English",
    meta: "Track #4A6FA0 · Sarvam Regional Bridge",
    items: [
      { id: "eng1", code: "EN-01", title: "12 Real-World Communication Lessons", meta: "Workplace Calls · Greetings · Confidence", href: "/practice", hoverBg: "#4A6FA0", hoverFg: "#FFFFFF" },
      { id: "eng2", code: "EN-02", title: "150 Practical Vocabulary & Pronunciation Cards", meta: "Slow Audio · Clarity Feedback", href: "/practice", hoverBg: "#4A6FA0", hoverFg: "#FFFFFF" },
      { id: "eng3", code: "EN-03", title: "11-Language Regional Bridge Translator", meta: "36 States & UTs Mapped via Sarvam AI", href: "/practice", hoverBg: "#4A6FA0", hoverFg: "#FFFFFF" },
      { id: "eng4", code: "EN-04", title: "Calm Spoken Role-Play & Daily Plan", meta: "No Punitive Streaks · Non-Judgmental", href: "/coach", hoverBg: "#4A6FA0", hoverFg: "#FFFFFF" },
    ],
  },
];

const FAQ_ITEMS = [
  {
    q: "(01) How does Vidhwan protect school learners & prevent cheating?",
    a: "School Revision enforces the minor_safe guard profile: strict off-topic refusal, zero public peer rankings, and Socratic multi-level hints instead of exposing final answers immediately.",
  },
  {
    q: "(02) Are metrics and code executions real or simulated?",
    a: "Everything inside the signed-in workspace is live. Quizzes score against backend SQL banks, code runs inside isolated FastAPI/sandbox runners, and dashboards reflect real PostgreSQL attempt counts.",
  },
  {
    q: "(03) Why is a login required before entering workspace modules?",
    a: "Each submission updates your personal topic mastery, adaptive daily learning plan, and active-day streak in PostgreSQL. Sign in with OTP verification or create a free account to begin.",
  },
  {
    q: "(04) Which Indian regional languages are supported in Spoken English?",
    a: "Sarvam AI bridges English explanations across 11 Indian languages mapped across 36 States and Union Territories, toggleable anytime between Regional Bridge and Direct English modes.",
  },
];

function PackGeometricBand({ color, softColor, variant }) {
  return (
    <svg viewBox="0 0 320 96" className="w-full h-24 block shrink-0" aria-hidden="true">
      <rect width="320" height="96" fill={softColor} />
      {variant === 0 && (
        <g fill={color}>
          <rect x="0" y="0" width="48" height="48" />
          <rect x="48" y="48" width="48" height="48" />
          <rect x="144" y="0" width="64" height="32" />
          <rect x="208" y="32" width="48" height="64" />
          <rect x="272" y="0" width="48" height="48" />
        </g>
      )}
      {variant === 1 && (
        <g fill={color}>
          <rect x="16" y="16" width="80" height="24" />
          <rect x="16" y="56" width="80" height="24" />
          <rect x="128" y="0" width="32" height="96" />
          <rect x="192" y="24" width="112" height="48" />
        </g>
      )}
      {variant === 2 && (
        <g fill={color}>
          <rect x="0" y="0" width="96" height="32" />
          <rect x="96" y="32" width="96" height="32" />
          <rect x="192" y="64" width="128" height="32" />
          <rect x="240" y="0" width="32" height="32" />
        </g>
      )}
      {variant === 3 && (
        <g fill={color}>
          <rect x="0" y="32" width="32" height="64" />
          <rect x="64" y="0" width="32" height="64" />
          <rect x="128" y="32" width="64" height="32" />
          <rect x="224" y="0" width="48" height="96" />
        </g>
      )}
    </svg>
  );
}

export function HeroBanner() {
  return (
    <section
      id="hero"
      className="pt-28 pb-12 sm:pt-32 sm:pb-16 border-b border-[var(--ink)]"
      style={{ backgroundColor: "var(--paper)", color: "var(--ink)" }}
    >
      <div className="v-grid">
        {/* Top Metadata Row */}
        <div className="col-span-full grid grid-cols-1 sm:grid-cols-12 gap-4 items-start">
          <div className="sm:col-span-5 text-sm sm:text-base font-medium leading-snug">
            <div>Vidhwan Labs</div>
            <div className="text-[var(--ink-soft)]">AI Learning &amp; Coaching Workspace</div>
          </div>

          <div className="sm:col-span-3">
            <a href="#about" className="u-anim text-xs font-medium text-[var(--ink)]">
              (About the platform)
            </a>
          </div>

          <div className="sm:col-span-4 sm:text-right text-xs font-medium tnum text-[var(--ink)]">
            <div>400 CS · 300 APTITUDE · 60 CODE</div>
            <div className="text-[var(--ink-soft)]">11 INDIAN LANGUAGES · LIVE DB SYNC</div>
          </div>
        </div>

        {/* Interactive Pixel-Matrix Centerpiece */}
        <div className="col-span-full">
          <HeroPixelCanvas />
        </div>

        {/* Bottom Split Typographic Statement */}
        <div className="col-span-full mt-10 pt-8 border-t border-[var(--line)] grid grid-cols-1 lg:grid-cols-12 gap-6 items-end">
          <div className="lg:col-span-2 text-xs font-medium text-[var(--ink-soft)]">
            (Overview)
          </div>

          <div className="lg:col-span-7 space-y-1 t-lead text-[var(--ink)] min-w-0">
            <h1 className="sr-only">
              Learn with purpose. Practise with intelligence. Progress with Vidhwan.
            </h1>
            <div className="flex flex-wrap justify-between gap-x-6 border-b border-[var(--line)] pb-2">
              <span>Learn with purpose.</span>
              <span className="text-[var(--accent)]">Practise with intelligence.</span>
            </div>
            <div className="flex flex-wrap justify-between gap-x-6 pt-1">
              <span>Structured modules,</span>
              <span className="text-[var(--signal)] font-semibold">Progress with Vidhwan.</span>
            </div>
          </div>

          <div className="lg:col-span-3 flex flex-wrap lg:justify-end items-center gap-3">
            <Link href="/register">
              <Button variant="primary" size="md">
                Get Started <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
            <Link href="/overview" className="u-anim text-xs font-medium text-[var(--ink)] py-2">
              (Explore)
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}

export function PlatformIntroduction() {
  return (
    <section
      id="about"
      className="v-sec border-b border-[var(--ink)]"
      style={{ backgroundColor: "var(--paper)", color: "var(--ink)" }}
    >
      <div className="v-grid gap-y-8">
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
          <p className="lg:col-span-3 text-xs font-medium text-[var(--ink-soft)]">(About)</p>
          <h2 className="lg:col-span-9 t-h2-ed text-[var(--ink)]">
            One unified coaching architecture built around structured practice, isolated code verification, and transparent progress.
          </h2>
        </div>

        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-6 pt-4">
          <p className="lg:col-start-4 lg:col-span-4 text-sm sm:text-base text-[var(--ink-soft)] leading-relaxed">
            Rather than fragmenting quizzes, coding sandboxes, spoken language drills, and AI guidance across disconnected tools, Vidhwan adapts a single PostgreSQL mastery graph to each learner profile.
          </p>
          <p className="lg:col-span-5 text-sm sm:text-base text-[var(--ink-soft)] leading-relaxed">
            Sign in with OTP verification to unlock adaptive daily schedules, Socratic coding hints, rubric-graded interviews, ATS resume checks, and minor-safe CBSE Maths tutoring.
          </p>
        </div>
      </div>
    </section>
  );
}

export function LearningPacksShowcase() {
  const { switchPack } = useApp();
  const list = Object.values(PACKS);

  const stats = [
    { val: "760+", label: "Verified questions" },
    { val: "400", label: "CS Core MCQs (8 topics)" },
    { val: "300", label: "Aptitude drills" },
    { val: "60", label: "Coding sandbox tasks" },
    { val: "11", label: "Indian bridge languages" },
  ];

  return (
    <section
      id="tracks"
      className="v-sec border-b border-white/20"
      style={{ backgroundColor: "var(--ink)", color: "#FFFFFF" }}
    >
      <div className="v-grid gap-y-12">
        {/* (In numbers) Real Seeded Counts */}
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-6 pb-12 border-b border-white/15">
          <p className="lg:col-span-2 text-xs font-medium text-[#A4B8C5]">(In numbers)</p>
          <div className="lg:col-span-10 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-6">
            {stats.map((s) => (
              <div key={s.label} className="border-l border-white/20 pl-4 min-w-0">
                <div className="text-3xl sm:text-4xl font-semibold tnum text-white">{s.val}</div>
                <div className="text-xs text-[#B9C7D2] mt-1">{s.label}</div>
              </div>
            ))}
          </div>
        </div>

        {/* (Tracks) 4 Color-Band Cards */}
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-4 items-end">
          <p className="lg:col-span-3 text-xs font-medium text-[#A4B8C5]">(Learning packs)</p>
          <div className="lg:col-span-9 flex flex-wrap items-end justify-between gap-4">
            <h2 className="t-h2-ed text-white max-w-2xl">
              Four color-coded learning packs sharing one consistent architectural system.
            </h2>
            <Link href="/learning-packs" className="u-anim text-xs font-medium text-[#E5EFF8]">
              (Compare all packs)
            </Link>
          </div>
        </div>

        <div className="col-span-full grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {list.map((p, idx) => {
            const isGuardrail = p.status === "design_guardrail_only";
            const safety = SAFETY_PROFILES[p.safety_profile];
            const href = isGuardrail ? "/learning-packs" : "/dashboard";
            return (
              <Link
                key={p.pack_id}
                href={href}
                onClick={() => !isGuardrail && switchPack(p.pack_id)}
                className="flex flex-col justify-between group border border-white/15 transition-transform hover:-translate-y-0.5"
                style={{ backgroundColor: p.accent_color, color: "#FFFFFF" }}
              >
                <PackGeometricBand
                  color={p.accent_color}
                  softColor={p.accent_soft}
                  variant={idx % 4}
                />

                <div className="p-5 flex-1 flex flex-col justify-between gap-5">
                  <div>
                    <div className="text-[11px] font-medium uppercase tracking-wider opacity-85 mb-2">
                      {p.badge_text} · {isGuardrail ? "Design Guardrail" : "Active Track"}
                    </div>
                    <h3 className="text-xl font-semibold tracking-tight leading-tight text-white">
                      {p.display_name}
                    </h3>
                    <p className="text-xs mt-2.5 leading-relaxed opacity-90 text-white">
                      {p.short_description}
                    </p>
                  </div>

                  <div className="pt-3 border-t border-white/25 flex items-center justify-between text-xs font-medium">
                    <span className="truncate">{safety?.label}</span>
                    <ArrowUpRight className="w-4 h-4 shrink-0 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      </div>
    </section>
  );
}

export function HowVidhwanWorks() {
  return (
    <section
      id="programme"
      className="v-sec border-b border-[var(--ink)]"
      style={{ backgroundColor: "var(--paper-raised)", color: "var(--ink)" }}
    >
      <div className="v-grid gap-y-10">
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
          <p className="lg:col-span-3 text-xs font-medium text-[var(--ink-soft)]">(Curriculum index)</p>
          <h2 className="lg:col-span-9 t-h2-ed text-[var(--ink)]">
            Every workflow structured by track and ready on sign-in.
          </h2>
        </div>

        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-8">
          {PROGRAMME_COLUMNS.map((col) => (
            <div key={col.num} className="lg:col-span-4 min-w-0">
              <div className="text-4xl font-semibold tnum text-[var(--ink)] mb-2">{col.num}</div>
              <h3 className="text-lg font-semibold text-[var(--ink)]">{col.title}</h3>
              <p className="text-xs text-[var(--ink-soft)] mt-0.5 mb-5">{col.meta}</p>

              <ul className="v-list-rule">
                {col.items.map((item) => (
                  <li key={item.id}>
                    <Link
                      href={item.href}
                      className="v-session-row group"
                      style={{ "--hover-bg": item.hoverBg, "--hover-fg": item.hoverFg }}
                    >
                      <div className="flex items-center justify-between text-[11px] font-medium opacity-75 tnum">
                        <span>{item.code}</span>
                        <span>(Open)</span>
                      </div>
                      <div className="text-sm font-semibold mt-1">{item.title}</div>
                      <div className="text-xs opacity-80 mt-0.5">{item.meta}</div>
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export function KeyCapabilitiesSection() {
  return null;
}

export function AICoachingAndAnalyticsSection() {
  return null;
}

export function InteractiveInterfacePreview() {
  const [tab, setTab] = useState("coding");
  const tabs = [
    { id: "coding", label: "Coding Runner" },
    { id: "quiz", label: "CS & Aptitude Bank" },
    { id: "voice", label: "Regional English Bridge" },
  ];

  return (
    <section
      className="v-sec border-b border-[var(--ink)]"
      style={{ backgroundColor: "var(--paper)", color: "var(--ink)" }}
    >
      <div className="v-grid gap-y-8">
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-4 items-end">
          <p className="lg:col-span-3 text-xs font-medium text-[var(--ink-soft)]">(Workspace preview)</p>
          <div className="lg:col-span-9 flex flex-wrap items-end justify-between gap-4">
            <h2 className="t-h2-ed text-[var(--ink)]">
              Inspect the real workspace tools before signing in.
            </h2>
            <div className="flex border border-[var(--ink)] bg-[var(--paper-raised)]">
              {tabs.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id)}
                  className={`px-3.5 py-2 text-xs font-medium cursor-pointer border-r border-[var(--line)] last:border-r-0 transition-colors ${
                    tab === t.id
                      ? "bg-[var(--ink)] text-white"
                      : "text-[var(--ink-soft)] hover:text-[var(--ink)]"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="col-span-full border border-[var(--ink)] bg-[var(--paper-raised)] p-5 sm:p-7">
          {tab === "coding" && (
            <div className="grid md:grid-cols-2 gap-6 items-stretch">
              <div className="flex flex-col justify-between space-y-4">
                <div>
                  <span className="text-xs font-semibold text-[var(--accent)]">(Server-Isolated Execution)</span>
                  <h3 className="text-xl font-semibold text-[var(--ink)] mt-1">
                    Two Sum · Python / Java / C++ / C
                  </h3>
                  <p className="text-xs sm:text-sm text-[var(--ink-soft)] mt-2 leading-relaxed">
                    Runs your code cleanly against sample and hidden test cases on the FastAPI backend—never simulated in the browser—with 3 progressive Socratic hints.
                  </p>
                </div>
                <div className="border-t border-[var(--line)] pt-3 flex items-center justify-between text-xs">
                  <span className="text-[var(--ink-soft)]">Requires account sign-in to save submissions</span>
                  <Link href="/coding" className="u-anim font-semibold text-[var(--accent)]">
                    Open Coding Lab
                  </Link>
                </div>
              </div>
              <pre className="p-4 bg-[var(--ink)] text-[#F1F5F9] font-mono text-xs overflow-x-auto leading-relaxed border border-[var(--ink)]">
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
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              {[
                { name: "Data Structures (50)", color: "#2876B9" },
                { name: "Algorithms / DAA (50)", color: "#2876B9" },
                { name: "Operating Systems (50)", color: "#2876B9" },
                { name: "DBMS & SQL (50)", color: "#2876B9" },
                { name: "Computer Networks (50)", color: "#159C87" },
                { name: "OOP Concepts (50)", color: "#159C87" },
                { name: "System Design (50)", color: "#4A6FA0" },
                { name: "Comp. Architecture (50)", color: "#5FA8A0" },
              ].map((s) => (
                <div
                  key={s.name}
                  className="p-4 border border-[var(--line)] bg-[var(--paper)]"
                  style={{ borderLeft: `4px solid ${s.color}` }}
                >
                  <div className="font-semibold text-[var(--ink)]">{s.name}</div>
                  <div className="text-[var(--ink-soft)] mt-1">Instant step explanation</div>
                </div>
              ))}
            </div>
          )}

          {tab === "voice" && (
            <div className="grid md:grid-cols-3 gap-4 text-xs">
              <div className="p-4 border border-[var(--line)] bg-[var(--paper)]">
                <div className="font-semibold text-[var(--accent)] mb-1">(01 · Native Input)</div>
                <p className="text-[var(--ink)]">Type or speak naturally in Hindi, Kannada, Tamil, Telugu, Marathi, or 6 more Indian languages.</p>
              </div>
              <div className="p-4 border border-[var(--line)] bg-[var(--paper)]">
                <div className="font-semibold text-[var(--signal)] mb-1">(02 · Simple &amp; Polite)</div>
                <p className="text-[var(--ink)]">Sarvam AI returns crisp Simple English and Workplace-Polite phrasing without intimidating grammar jargon.</p>
              </div>
              <div className="p-4 border border-[var(--line)] bg-[var(--paper)]">
                <div className="font-semibold text-[#4A6FA0] mb-1">(03 · Clarity Loop)</div>
                <p className="text-[var(--ink)]">Listen at slower pacing and evaluate pronunciation safely inside your signed-in workspace.</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

export function TrustAndCTASection() {
  const [openIdx, setOpenIdx] = useState(0);

  return (
    <>
      <section
        className="v-sec border-b border-[var(--ink)]"
        style={{ backgroundColor: "var(--paper-raised)", color: "var(--ink)" }}
      >
        <div className="v-grid gap-y-8">
          <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-4">
            <p className="lg:col-span-3 text-xs font-medium text-[var(--ink-soft)]">(FAQ &amp; Safeguards)</p>
            <div className="lg:col-span-9 divide-y divide-[var(--ink)] border-t border-b border-[var(--ink)]">
              {FAQ_ITEMS.map((item, idx) => {
                const open = openIdx === idx;
                return (
                  <div key={item.q}>
                    <button
                      type="button"
                      onClick={() => setOpenIdx(open ? -1 : idx)}
                      aria-expanded={open}
                      className="w-full py-5 flex items-center justify-between gap-4 text-left cursor-pointer"
                    >
                      <span className="text-sm sm:text-base font-semibold text-[var(--ink)]">
                        {item.q}
                      </span>
                      {open ? (
                        <Minus className="w-4 h-4 shrink-0 text-[var(--ink)]" />
                      ) : (
                        <Plus className="w-4 h-4 shrink-0 text-[var(--ink)]" />
                      )}
                    </button>
                    {open && (
                      <p className="pb-5 text-xs sm:text-sm text-[var(--ink-soft)] leading-relaxed max-w-3xl">
                        {item.a}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      <section
        className="v-sec border-b border-white/15"
        style={{ backgroundColor: "var(--ink)", color: "#FFFFFF" }}
      >
        <div className="v-grid gap-y-6 items-end">
          <div className="col-span-full lg:col-span-8 space-y-4">
            <VidhwanLogo theme="dark" size={34} />
            <h2 className="t-h2-ed text-white">
              Ready to track real submissions and skill mastery?
            </h2>
            <p className="text-sm text-[#B9C7D2] max-w-xl">
              Create your account or sign in with OTP to enter the live workspace across Placement Engineering, CBSE Revision, or Spoken English.
            </p>
          </div>
          <div className="col-span-full lg:col-span-4 flex flex-wrap lg:justify-end gap-3">
            <Link href="/register">
              <Button variant="brand" size="lg">
                Create Free Account <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
            <Link href="/login">
              <Button variant="secondary" size="lg">
                Sign In
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}

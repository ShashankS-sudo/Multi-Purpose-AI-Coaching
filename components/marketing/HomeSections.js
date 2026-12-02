"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, ArrowUpRight, Plus, Minus, CheckCircle2, ShieldCheck } from "lucide-react";
import HeroPixelCanvas from "@/components/marketing/HeroPixelCanvas";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { PACKS, SAFETY_PROFILES } from "@/config/packs";
import { useApp } from "@/components/layout/AppProvider";
import { Button } from "@/components/ui/Button";

const WORKFLOW_STEPS = [
  { num: "01", title: "Choose Your Track", desc: "Select Placement Engineering, School Revision, or Adult English along with English, Hindi, or Kannada support." },
  { num: "02", title: "Benchmark Your Skills", desc: "Complete diagnostic questions across CS subjects, aptitude, mathematics, or everyday speaking scenarios." },
  { num: "03", title: "Practise with Guidance", desc: "Solve coding challenges with step-by-step hints and refine spoken communication using bilingual feedback." },
  { num: "04", title: "Build Steady Mastery", desc: "Every completed activity updates your readiness overview and daily study schedule automatically." },
];

const PROGRAMME_COLUMNS = [
  {
    num: "01",
    title: "Placement Engineering",
    meta: "Undergraduate & Final-Year Preparation",
    accent: "#2876B9",
    items: [
      { id: "dsa", code: "CS", title: "400 CS Core Questions (DSA, OS, DBMS, CN, OOP)", meta: "Adaptive Practice · Step-by-Step Explanations", href: "/aptitude", hoverBg: "#2876B9", hoverFg: "#FFFFFF" },
      { id: "apt", code: "AP", title: "300 Quant, Logical & Verbal Aptitude Drills", meta: "Timed Mode · Accuracy Breakdown", href: "/aptitude", hoverBg: "#2876B9", hoverFg: "#FFFFFF" },
      { id: "code", code: "CD", title: "60 Coding Problems in Python, Java, C & C++", meta: "Isolated Code Runner · Guided Hints", href: "/coding", hoverBg: "#2876B9", hoverFg: "#FFFFFF" },
      { id: "int", code: "IN", title: "Technical Mock Interviews & Resume Review", meta: "0–5 Clarity Rubrics · ATS Feedback", href: "/interview", hoverBg: "#2876B9", hoverFg: "#FFFFFF" },
    ],
  },
  {
    num: "02",
    title: "School Revision",
    meta: "CBSE Class 9–10 · Minor-Safe Environment",
    accent: "#159C87",
    items: [
      { id: "math", code: "SC", title: "60 Verified CBSE Class 9–10 Maths Problems", meta: "Quadratics · Trigonometry · Geometry", href: "/aptitude", hoverBg: "#159C87", hoverFg: "#FFFFFF" },
      { id: "les", code: "LS", title: "12 Micro-Lessons with Guided Step Breakdown", meta: "Bilingual Support · Steady Pacing", href: "/practice", hoverBg: "#159C87", hoverFg: "#FFFFFF" },
      { id: "saf", code: "AI", title: "Minor-Safe Maths Doubt Tutor", meta: "Curriculum Scoped · Off-Topic Protection", href: "/coach", hoverBg: "#159C87", hoverFg: "#FFFFFF" },
      { id: "tch", code: "DP", title: "DPDP Minor-Safe Progress & Daily Plan", meta: "Guided Study Pacing · Zero Leaderboards", href: "/learning-plan", hoverBg: "#159C87", hoverFg: "#FFFFFF" },
    ],
  },
  {
    num: "03",
    title: "Adult English",
    meta: "English, Hindi & Kannada Coaching",
    accent: "#4A6FA0",
    items: [
      { id: "eng1", code: "EN", title: "12 Real-World Communication Lessons", meta: "Workplace Calls · Greetings · Confidence", href: "/practice", hoverBg: "#4A6FA0", hoverFg: "#FFFFFF" },
      { id: "eng2", code: "VB", title: "150 Practical Vocabulary & Pronunciation Cards", meta: "Slow Audio · Clarity Evaluation", href: "/practice", hoverBg: "#4A6FA0", hoverFg: "#FFFFFF" },
      { id: "eng3", code: "BR", title: "English, Hindi & Kannada Language Bridge", meta: "Side-by-Side Simple & Polite Phrasing", href: "/practice", hoverBg: "#4A6FA0", hoverFg: "#FFFFFF" },
      { id: "eng4", code: "RP", title: "Calm Spoken Role-Play & Daily Plan", meta: "Gentle Non-Punitive Practice", href: "/coach", hoverBg: "#4A6FA0", hoverFg: "#FFFFFF" },
    ],
  },
];

const FAQ_ITEMS = [
  {
    q: "How does Vidhwan protect school learners & guide independent thinking?",
    a: "School Revision uses strict minor-safe moderation: academic topic scoping, no public peer leaderboards, and multi-level hints that teach reasoning rather than giving away direct answers.",
  },
  {
    q: "Are the practice exercises, code runner, and progress reports real?",
    a: "Yes. Inside your signed-in workspace, practice questions score against verified curriculum banks, code runs against real sample and hidden test cases, and analytics reflect your actual attempts.",
  },
  {
    q: "Why is signing in required before opening workspace modules?",
    a: "Every quiz, coding run, and speaking drill is saved to your personal profile so your readiness score and daily study plan adapt accurately over time.",
  },
  {
    q: "Which languages are supported by the Language Bridge?",
    a: "You can practise and view bilingual explanations across three supported languages—English, Hindi, and Kannada—switching anytime between guided bridge and direct English.",
  },
];

function PackGeometricBand({ color, softColor, variant }) {
  return (
    <svg viewBox="0 0 320 80" className="w-full h-20 block shrink-0 border-b border-white/15" aria-hidden="true">
      <rect width="320" height="80" fill={softColor} />
      {variant === 0 && (
        <g fill={color}>
          <rect x="0" y="0" width="40" height="40" />
          <rect x="40" y="40" width="40" height="40" />
          <rect x="132" y="0" width="88" height="20" />
          <rect x="176" y="40" width="44" height="40" />
          <rect x="264" y="0" width="56" height="40" />
        </g>
      )}
      {variant === 1 && (
        <g fill={color}>
          <rect x="16" y="14" width="88" height="18" />
          <rect x="16" y="48" width="88" height="18" />
          <rect x="136" y="0" width="24" height="80" />
          <rect x="192" y="18" width="112" height="44" />
        </g>
      )}
      {variant === 2 && (
        <g fill={color}>
          <rect x="0" y="0" width="96" height="26" />
          <rect x="96" y="27" width="96" height="26" />
          <rect x="192" y="54" width="128" height="26" />
          <rect x="256" y="0" width="32" height="27" />
        </g>
      )}
      {variant === 3 && (
        <g fill={color}>
          <rect x="0" y="24" width="32" height="56" />
          <rect x="64" y="0" width="32" height="56" />
          <rect x="128" y="26" width="64" height="26" />
          <rect x="224" y="0" width="48" height="80" />
        </g>
      )}
    </svg>
  );
}

export function HeroBanner() {
  return (
    <section
      id="hero"
      className="v-blueprint-grid pt-28 md:pt-[76px] pb-10 sm:pb-14 border-b border-[var(--ink)]"
      style={{ backgroundColor: "var(--paper)", color: "var(--ink)" }}
    >
      <div className="v-grid">
        {/* Interactive Pixel-Matrix Signature Visual Directly Below Navbar */}
        <div className="col-span-full v-reveal">
          <HeroPixelCanvas />
        </div>

        {/* Clean Split Typographic Statement & Actions */}
        <div className="col-span-full mt-7 pt-6 border-t border-[var(--ink)] grid grid-cols-1 lg:grid-cols-12 gap-6 items-end">
          <div className="lg:col-span-8 space-y-2.5 min-w-0">
            <h1 className="t-lead text-[var(--ink)] font-semibold tracking-tight">
              Learn with purpose.{" "}
              <span className="text-[var(--accent)]">Practise with intelligence.</span>
              <span className="block mt-1">
                <span className="text-[var(--ink-soft)] font-medium">Structured modules. </span>
                <span className="text-[var(--signal)] font-semibold">Progress with Vidhwan.</span>
              </span>
            </h1>
            <p className="text-xs sm:text-sm text-[var(--ink-soft)] leading-relaxed max-w-2xl">
              Structured CS &amp; aptitude banks, multi-language coding labs, bilingual spoken English coaching across English, Hindi, and Kannada, and minor-safe CBSE Maths tutoring in one cohesive workspace.
            </p>
          </div>

          <div className="lg:col-span-4 flex flex-wrap lg:justify-end items-center gap-3">
            <Link href="/register">
              <Button variant="primary" size="md">
                Get Started <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
            <Link href="/overview">
              <Button variant="secondary" size="md">
                Explore Platform
              </Button>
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
      title: "Unified Learning Path",
      body: "Instead of scattering quizzes, coding practice, interview rooms, and speaking drills across separate apps, Vidhwan brings your entire daily plan into one structured workspace.",
      accent: "var(--accent)",
    },
    {
      title: "Guided Practice & Feedback",
      body: "Every activity pairs immediate explanations, progressive hints, and spoken pronunciation feedback so learners steadily build fluency without guesswork.",
      accent: "var(--signal)",
    },
    {
      title: "Safety & Clarity by Track",
      body: "Each learning pack applies tailored coaching rules—supporting competitive engineering placement, minor-safe Class 9–10 revision, and calm adult communication practice.",
      accent: "var(--pack-english)",
    },
  ];

  return (
    <section
      id="about"
      className="v-sec border-b border-[var(--ink)]"
      style={{ backgroundColor: "var(--paper-raised)", color: "var(--ink)" }}
    >
      <div className="v-grid gap-y-10">
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
          <p className="lg:col-span-3 text-xs font-medium uppercase tracking-wider text-[var(--ink-soft)]">
            Platform Overview
          </p>
          <h2 className="lg:col-span-9 t-h2-ed text-[var(--ink)] max-w-4xl">
            One unified coaching environment built around structured practice, isolated code verification, and transparent progress.
          </h2>
        </div>

        <div className="col-span-full grid grid-cols-1 md:grid-cols-3 border-t border-l border-[var(--line)]">
          {pillars.map((pillar) => (
            <div
              key={pillar.title}
              className="p-6 sm:p-7 border-r border-b border-[var(--line)] bg-[var(--paper-raised)] flex flex-col justify-between gap-4"
            >
              <div className="space-y-2.5">
                <div className="w-6 h-1" style={{ backgroundColor: pillar.accent }} aria-hidden="true" />
                <h3 className="text-base sm:text-lg font-semibold text-[var(--ink)]">
                  {pillar.title}
                </h3>
                <p className="text-xs sm:text-sm text-[var(--ink-soft)] leading-relaxed">
                  {pillar.body}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export function LearningPacksShowcase() {
  const { switchPack } = useApp();
  const list = Object.values(PACKS);

  const stats = [
    { val: "760+", label: "Curated practice items", accent: "#2876B9" },
    { val: "400", label: "CS fundamentals questions", accent: "#2876B9" },
    { val: "300", label: "Aptitude drills", accent: "#159C87" },
    { val: "60", label: "Coding challenges", accent: "#4A6FA0" },
    { val: "3", label: "Supported languages", accent: "#5FA8A0" },
  ];

  return (
    <section
      id="tracks"
      className="v-sec border-b border-white/20"
      style={{ backgroundColor: "var(--ink)", color: "#FFFFFF" }}
    >
      <div className="v-grid gap-y-12">
        {/* Curriculum Scale Overview */}
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-6 pb-12 border-b border-white/15">
          <div className="lg:col-span-2 text-xs font-medium uppercase tracking-wider text-[#A4B8C5]">
            Curriculum Scale
          </div>
          <div className="lg:col-span-10 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-5">
            {stats.map((s) => (
              <div
                key={s.label}
                className="border-t-2 pt-4 min-w-0"
                style={{ borderColor: s.accent }}
              >
                <div className="text-3xl sm:text-4xl font-semibold tnum text-white">{s.val}</div>
                <div className="text-xs text-[#B9C7D2] mt-1.5 leading-snug">{s.label}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Learning Packs Grid */}
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-4 items-end">
          <p className="lg:col-span-3 text-xs font-medium uppercase tracking-wider text-[#A4B8C5]">
            Learning Packs
          </p>
          <div className="lg:col-span-9 flex flex-wrap items-end justify-between gap-4">
            <h2 className="t-h2-ed text-white max-w-2xl">
              Dedicated learning tracks built on one shared academic standard.
            </h2>
            <Link href="/learning-packs" className="u-anim text-xs font-medium text-[#E5EFF8]">
              Compare all packs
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
                className="flex flex-col justify-between group border border-white/20 transition-all duration-150 hover:-translate-y-1 hover:border-white"
                style={{ backgroundColor: p.accent_color, color: "#FFFFFF" }}
              >
                <PackGeometricBand
                  color={p.accent_color}
                  softColor={p.accent_soft}
                  variant={idx % 4}
                />

                <div className="p-5 flex-1 flex flex-col justify-between gap-6">
                  <div>
                    <div className="flex items-center justify-between gap-2 text-[11px] font-medium uppercase tracking-wider opacity-90 mb-3">
                      <span>{p.badge_text}</span>
                      <span className="px-1.5 py-0.5 bg-white/15 text-[10px]">
                        {isGuardrail ? "Reference" : "Active"}
                      </span>
                    </div>
                    <h3 className="text-xl font-semibold tracking-tight leading-tight text-white">
                      {p.display_name}
                    </h3>
                    <p className="text-xs mt-2.5 leading-relaxed opacity-95 text-white/90">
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
      <div className="v-grid gap-y-12">
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
          <p className="lg:col-span-3 text-xs font-medium uppercase tracking-wider text-[var(--ink-soft)]">
            How Vidhwan Works
          </p>
          <h2 className="lg:col-span-9 t-h2-ed text-[var(--ink)]">
            Every workflow structured by track and ready from day one.
          </h2>
        </div>

        {/* 4-Step Workflow */}
        <div className="col-span-full grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 border border-[var(--ink)] bg-[var(--paper)]">
          {WORKFLOW_STEPS.map((st, idx) => (
            <div
              key={st.num}
              className={`p-5 flex flex-col justify-between gap-3 ${
                idx < WORKFLOW_STEPS.length - 1 ? "border-b lg:border-b-0 lg:border-r border-[var(--ink)]" : ""
              }`}
            >
              <div className="flex items-center justify-between text-xs font-semibold tnum text-[var(--accent)]">
                <span>Step {st.num}</span>
                {idx < WORKFLOW_STEPS.length - 1 && (
                  <ArrowRight className="w-3.5 h-3.5 text-[var(--ink-soft)] hidden lg:inline" />
                )}
              </div>
              <div>
                <h3 className="text-sm font-semibold text-[var(--ink)]">{st.title}</h3>
                <p className="text-xs text-[var(--ink-soft)] mt-1.5 leading-relaxed">{st.desc}</p>
              </div>
            </div>
          ))}
        </div>

        {/* 3-Column Curriculum Overview */}
        <div className="col-span-full grid grid-cols-1 md:grid-cols-3 gap-8 pt-2">
          {PROGRAMME_COLUMNS.map((col) => (
            <div key={col.num} className="min-w-0 flex flex-col">
              <div className="flex items-baseline justify-between mb-1">
                <span className="text-3xl font-semibold tnum text-[var(--ink)]">{col.num}</span>
                <span className="w-3 h-3 inline-block" style={{ backgroundColor: col.accent }} aria-hidden="true" />
              </div>
              <h3 className="text-lg font-semibold text-[var(--ink)]">{col.title}</h3>
              <p className="text-xs text-[var(--ink-soft)] mt-0.5 mb-4">{col.meta}</p>

              <ul className="v-list-rule flex-1">
                {col.items.map((item) => (
                  <li key={item.id}>
                    <Link
                      href={item.href}
                      className="v-session-row group"
                      style={{ "--hover-bg": item.hoverBg, "--hover-fg": item.hoverFg }}
                    >
                      <div className="flex items-center justify-between text-[11px] font-medium opacity-75">
                        <span>{item.code}</span>
                        <span className="inline-flex items-center gap-1">
                          Open <ArrowUpRight className="w-3 h-3" />
                        </span>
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
    { id: "coding", label: "Coding Sandbox" },
    { id: "quiz", label: "Subject & Aptitude Bank" },
    { id: "voice", label: "Language Bridge" },
  ];

  return (
    <section
      className="v-sec border-b border-[var(--ink)]"
      style={{ backgroundColor: "var(--paper)", color: "var(--ink)" }}
    >
      <div className="v-grid gap-y-8">
        <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-4 items-end">
          <p className="lg:col-span-3 text-xs font-medium uppercase tracking-wider text-[var(--ink-soft)]">
            Product Preview
          </p>
          <div className="lg:col-span-9 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 className="t-h2-ed text-[var(--ink)]">
                Explore how practice modules work together.
              </h2>
              <p className="text-xs sm:text-sm text-[var(--ink-soft)] mt-1">
                Hands-on coding evaluation, topic quizzes, and bilingual speaking support built for real study sessions.
              </p>
            </div>
            <div className="flex flex-wrap border border-[var(--ink)] bg-[var(--paper-raised)]">
              {tabs.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id)}
                  className={`px-3.5 py-2 text-xs font-medium cursor-pointer border-r border-[var(--line)] last:border-r-0 transition-colors ${
                    tab === t.id
                      ? "bg-[var(--ink)] text-white font-semibold"
                      : "text-[var(--ink-soft)] hover:text-[var(--ink)] hover:bg-[var(--paper)]"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="col-span-full border border-[var(--ink)] bg-[var(--paper-raised)] p-5 sm:p-7 min-w-0">
          {tab === "coding" && (
            <div className="grid md:grid-cols-2 gap-6 items-stretch min-w-0">
              <div className="flex flex-col justify-between space-y-5 min-w-0">
                <div className="space-y-3">
                  <span className="inline-block px-2 py-0.5 text-[11px] font-semibold bg-[var(--accent-soft)] text-[var(--accent)] border border-[var(--accent)]">
                    Isolated Code Sandbox
                  </span>
                  <h3 className="text-xl font-semibold text-[var(--ink)]">
                    Two Sum · Python / Java / C++ / C
                  </h3>
                  <p className="text-xs sm:text-sm text-[var(--ink-soft)] leading-relaxed">
                    Runs your solution cleanly against sample and hidden test cases with instant output feedback and three progressive hints when you get stuck.
                  </p>
                  <ul className="space-y-1.5 text-xs text-[var(--ink)] pt-1">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-3.5 h-3.5 text-[var(--signal)] shrink-0" />
                      <span>Four programming languages supported in the editor</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-3.5 h-3.5 text-[var(--signal)] shrink-0" />
                      <span>Step-by-step Socratic hints without giving away code</span>
                    </li>
                  </ul>
                </div>

                <div className="border-t border-[var(--line)] pt-3.5 flex items-center justify-between text-xs">
                  <span className="text-[var(--ink-soft)]">Sign in to run code and save submissions</span>
                  <Link href="/coding" className="u-anim font-semibold text-[var(--accent)] inline-flex items-center gap-1">
                    Open Coding Lab <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </div>

              <div className="border border-[var(--ink)] bg-[var(--ink)] text-[#F1F5F9] flex flex-col min-w-0">
                <div className="px-4 py-2 border-b border-white/15 flex items-center justify-between text-[11px] text-[#A4B8C5] font-mono">
                  <span>solution.py</span>
                  <span>Python 3</span>
                </div>
                <pre className="p-4 font-mono text-xs overflow-x-auto leading-relaxed flex-1">
{`1  def two_sum(nums, target):
2      seen = {}
3      for i, val in enumerate(nums):
4          if target - val in seen:
5              return [seen[target - val], i]
6          seen[val] = i`}
                </pre>
              </div>
            </div>
          )}

          {tab === "quiz" && (
            <div className="space-y-5">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                {[
                  { name: "Data Structures", color: "#2876B9" },
                  { name: "Algorithms (DAA)", color: "#2876B9" },
                  { name: "Operating Systems", color: "#2876B9" },
                  { name: "Database Systems", color: "#2876B9" },
                  { name: "Computer Networks", color: "#159C87" },
                  { name: "Object-Oriented Design", color: "#159C87" },
                  { name: "System Design", color: "#4A6FA0" },
                  { name: "Computer Architecture", color: "#5FA8A0" },
                ].map((s) => (
                  <div
                    key={s.name}
                    className="p-4 border border-[var(--line)] bg-[var(--paper)] hover:border-[var(--ink)] transition-colors"
                    style={{ borderLeft: `4px solid ${s.color}` }}
                  >
                    <div className="font-semibold text-[var(--ink)]">{s.name}</div>
                    <div className="text-[var(--ink-soft)] mt-1">Instant step explanations</div>
                  </div>
                ))}
              </div>
              <div className="border-t border-[var(--line)] pt-3.5 flex items-center justify-between text-xs">
                <span className="text-[var(--ink-soft)]">Includes 300 Quant, Logical &amp; Verbal questions plus CBSE Maths practice</span>
                <Link href="/aptitude" className="u-anim font-semibold text-[var(--signal)] inline-flex items-center gap-1">
                  Open Practice Bank <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          )}

          {tab === "voice" && (
            <div className="space-y-5">
              <div className="grid md:grid-cols-3 gap-4 text-xs">
                <div className="p-4 border border-[var(--line)] bg-[var(--paper)]" style={{ borderTop: "3px solid #2876B9" }}>
                  <div className="font-semibold text-[var(--accent)] mb-1.5">1. Familiar Language Input</div>
                  <p className="text-[var(--ink)] leading-relaxed">Write or practise using English, Hindi, or Kannada to build natural workplace sentences.</p>
                </div>
                <div className="p-4 border border-[var(--line)] bg-[var(--paper)]" style={{ borderTop: "3px solid #159C87" }}>
                  <div className="font-semibold text-[var(--signal)] mb-1.5">2. Simple &amp; Polite Versions</div>
                  <p className="text-[var(--ink)] leading-relaxed">Get clear Everyday English and Workplace-Polite suggestions without intimidating grammar jargon.</p>
                </div>
                <div className="p-4 border border-[var(--line)] bg-[var(--paper)]" style={{ borderTop: "3px solid #4A6FA0" }}>
                  <div className="font-semibold text-[#4A6FA0] mb-1.5">3. Audio &amp; Clarity Practice</div>
                  <p className="text-[var(--ink)] leading-relaxed">Listen at slower pacing and check spoken clarity calmly inside your signed-in workspace.</p>
                </div>
              </div>
              <div className="border-t border-[var(--line)] pt-3.5 flex items-center justify-between text-xs">
                <span className="text-[var(--ink-soft)]">Switch between English, Hindi, and Kannada anytime</span>
                <Link href="/practice" className="u-anim font-semibold text-[#4A6FA0] inline-flex items-center gap-1">
                  Open Practice Hub <ArrowRight className="w-3.5 h-3.5" />
                </Link>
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
          <div className="col-span-full grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-3 space-y-3">
              <p className="text-xs font-medium uppercase tracking-wider text-[var(--ink-soft)]">
                Trust &amp; FAQ
              </p>
              <div className="p-4 border border-[var(--line)] bg-[var(--paper)] space-y-2 text-xs">
                <div className="font-semibold text-[var(--ink)] inline-flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-[var(--signal)]" /> Learner-First Privacy
                </div>
                <p className="text-[var(--ink-soft)] leading-relaxed">
                  Consent-scoped accounts, minor-safe guardrails for schools, and transparent personal mastery tracking.
                </p>
              </div>
            </div>

            <div className="lg:col-span-9 divide-y divide-[var(--ink)] border-t border-b border-[var(--ink)]">
              {FAQ_ITEMS.map((item, idx) => {
                const open = openIdx === idx;
                return (
                  <div key={item.q}>
                    <button
                      type="button"
                      onClick={() => setOpenIdx(open ? -1 : idx)}
                      aria-expanded={open}
                      className="w-full py-5 flex items-center justify-between gap-4 text-left cursor-pointer hover:text-[var(--accent)] transition-colors"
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
        <div className="v-grid gap-y-8 items-end">
          <div className="col-span-full lg:col-span-7 space-y-4">
            <VidhwanLogo theme="dark" size={34} />
            <h2 className="t-h2-ed text-white">
              Ready to build measurable skill mastery?
            </h2>
            <p className="text-sm text-[#B9C7D2] max-w-xl leading-relaxed">
              Create your account or sign in to enter your structured workspace across Placement Engineering, CBSE School Revision, or Spoken English.
            </p>
          </div>

          <div className="col-span-full lg:col-span-5 flex flex-wrap lg:justify-end gap-3">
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

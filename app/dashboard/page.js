"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  Clock3,
  Code2,
  Compass,
  MessagesSquare,
  Plus,
  Flame,
  MoreHorizontal,
} from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { LoadingSkeleton, EmptyState } from "@/components/ui/Feedback";

const PICKED_BY_PACK = {
  placement_engineering: [
    {
      tag: "CODING",
      tagClass: "bg-[#EAF2F8] text-[#3B7BA8]",
      duration: "20 min",
      symbol: "⌘",
      symbolClass: "bg-[#EAF2F8] text-[#367EAF]",
      title: "Two Sum",
      desc: "Strengthen array & hash-map fundamentals against isolated test cases.",
      diff: "Easy",
      diffClass: "bg-[#E7F4EF] text-[#2B967E]",
      topic: "Arrays · Hash maps",
      href: "/coding",
    },
    {
      tag: "CS & APTITUDE",
      tagClass: "bg-[#E6F3F0] text-[#258E7C]",
      duration: "15 min",
      symbol: "◈",
      symbolClass: "bg-[#E5F3F0] text-[#299784]",
      title: "Operating Systems & DBMS",
      desc: "Practice 400 verified CS questions across all 8 placement subjects.",
      diff: "Medium",
      diffClass: "bg-[#F8F0E2] text-[#A77E3F]",
      topic: "8 CS Subjects",
      href: "/aptitude",
    },
    {
      tag: "INTERVIEW",
      tagClass: "bg-[#EDF0F4] text-[#657B93]",
      duration: "25 min",
      symbol: "▤",
      symbolClass: "bg-[#EDF0F4] text-[#667F98]",
      title: "Technical Mock Room",
      desc: "Explain concepts cleanly with 0–5 rubric scores on clarity and depth.",
      diff: "Guided",
      diffClass: "bg-[#EDF0F4] text-[#687D93]",
      topic: "Communication",
      href: "/interview",
    },
  ],
  school_revision: [
    {
      tag: "CBSE MATHS",
      tagClass: "bg-[#E6F3F0] text-[#258E7C]",
      duration: "15 min",
      symbol: "∑",
      symbolClass: "bg-[#E5F3F0] text-[#299784]",
      title: "Quadratic Equations",
      desc: "Practise CBSE Class 10 quadratic factorization and discriminant checks.",
      diff: "Easy",
      diffClass: "bg-[#E7F4EF] text-[#2B967E]",
      topic: "60 Verified Qs",
      href: "/aptitude",
    },
    {
      tag: "LESSONS",
      tagClass: "bg-[#EAF2F8] text-[#3B7BA8]",
      duration: "10 min",
      symbol: "◷",
      symbolClass: "bg-[#EAF2F8] text-[#367EAF]",
      title: "Trigonometry Refresher",
      desc: "Walk through 12 concise CBSE Maths lessons with bilingual explanations.",
      diff: "Guided",
      diffClass: "bg-[#EDF0F4] text-[#687D93]",
      topic: "12 Micro-Lessons",
      href: "/practice",
    },
    {
      tag: "MINOR-SAFE TUTOR",
      tagClass: "bg-[#EDF0F4] text-[#657B93]",
      duration: "15 min",
      symbol: "✳",
      symbolClass: "bg-[#EDF0F4] text-[#667F98]",
      title: "CBSE Maths Doubt Tutor",
      desc: "Ask step-by-step maths doubts inside a strictly scoped minor-safe room.",
      diff: "Safe Mode",
      diffClass: "bg-[#E7F4EF] text-[#2B967E]",
      topic: "Zero Rankings",
      href: "/coach",
    },
  ],
  adult_english: [
    {
      tag: "REGIONAL BRIDGE",
      tagClass: "bg-[#E6F3F0] text-[#258E7C]",
      duration: "10 min",
      symbol: "⌘",
      symbolClass: "bg-[#E5F3F0] text-[#299784]",
      title: "Sarvam AI Phrase Coach",
      desc: "Turn thoughts in 11 Indian languages into Simple & Polite English.",
      diff: "Beginner",
      diffClass: "bg-[#E7F4EF] text-[#2B967E]",
      topic: "36 States Mapped",
      href: "/practice",
    },
    {
      tag: "VOCABULARY",
      tagClass: "bg-[#EAF2F8] text-[#3B7BA8]",
      duration: "15 min",
      symbol: "◈",
      symbolClass: "bg-[#EAF2F8] text-[#367EAF]",
      title: "150 Everyday Cards",
      desc: "Build real workplace and travel vocabulary with audio pronunciation.",
      diff: "Easy",
      diffClass: "bg-[#E7F4EF] text-[#2B967E]",
      topic: "20 Micro-Lessons",
      href: "/practice",
    },
    {
      tag: "ROLE-PLAY",
      tagClass: "bg-[#EDF0F4] text-[#657B93]",
      duration: "15 min",
      symbol: "▤",
      symbolClass: "bg-[#EDF0F4] text-[#667F98]",
      title: "Gentle Spoken Check-In",
      desc: "Practise calm customer calls and interviews with kind corrections.",
      diff: "Guided",
      diffClass: "bg-[#EDF0F4] text-[#687D93]",
      topic: "No Penalties",
      href: "/coach",
    },
  ],
};

export default function DashboardPage() {
  const { activePack, user, isAuthenticated, safetyProfile } = useApp();
  const [readiness, setReadiness] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        if (activePack.pack_id === "school_revision") {
          const [ov, planRes] = await Promise.all([
            apiRequest("/api/school/overview", { skipCache: true }).catch(() => null),
            apiRequest("/api/school/plan", { skipCache: true }).catch(() => null),
          ]);
          if (cancelled) return;
          const topics = ov?.topics || [];
          const masteryMap = ov?.topic_mastery || {};
          const masteryValues = Object.values(masteryMap);
          const totalAttempts = masteryValues.reduce((acc, m) => acc + (m?.attempts ?? 0), 0);
          const focus = topics.slice(0, 4).map((t, idx) => ({
            id: t.id || `sch_${idx}`,
            name: t.name || "CBSE Maths Chapter",
            sub: `${masteryMap[t.id]?.attempts ?? 0} attempts recorded`,
            pct: Math.round(masteryMap[t.id]?.mastery ?? 0),
          }));
          const attemptedTopics = focus.filter((f) => f.pct > 0);
          const avg = attemptedTopics.length
            ? Math.round(attemptedTopics.reduce((a, b) => a + b.pct, 0) / attemptedTopics.length)
            : 0;
          const planItems = planRes?.items || [];
          const planDone = planItems.filter((i) => i.status === "completed").length;
          const planMinutes = planItems.reduce((acc, i) => acc + (i.estimated_minutes || i.minutes || 0), 0);
          setReadiness({
            score: avg,
            streak: 0,
            attempts: totalAttempts,
            planDone,
            planTotal: planItems.length,
            planMinutes,
            explanation: ov ? "Live CBSE topic mastery synced from backend" : "Unable to load overview",
            focus,
            nextTitle: planItems[0]?.title || "CBSE Class 9–10 Maths Quiz",
            nextMeta: planItems[0] ? `${planItems[0].estimated_minutes || 15} min · Planned today` : "60 verified CBSE questions",
            nextHref: "/aptitude",
          });
          return;
        }

        if (activePack.pack_id === "adult_english") {
          const ov = await apiRequest("/api/english/overview", { skipCache: true }).catch(() => null);
          if (cancelled) return;
          const lessonCount = (ov?.lessons || []).length;
          const vocabCount = (ov?.vocabulary || []).length;
          const completedLessons = ov?.completed_lessons ?? 0;
          const masteredVocab = ov?.vocab_mastered ?? 0;
          setReadiness({
            score: ov?.level || "A1",
            streak: ov?.active_days_7d ?? 0,
            attempts: completedLessons + masteredVocab,
            planDone: completedLessons,
            planTotal: lessonCount,
            planMinutes: lessonCount ? lessonCount * 10 : 0,
            explanation: ov ? "Live English curriculum from backend" : "Unable to load overview",
            focus: [
              {
                id: "e1",
                name: "Guided Micro-Lessons",
                sub: `${completedLessons} of ${lessonCount} completed`,
                pct: lessonCount ? Math.round((completedLessons / lessonCount) * 100) : 0,
              },
              {
                id: "e2",
                name: "Vocabulary Builder",
                sub: `${masteredVocab} of ${vocabCount} cards practised`,
                pct: vocabCount ? Math.round((masteredVocab / vocabCount) * 100) : 0,
              },
            ],
            nextTitle: "Sarvam Regional Phrase Bridge",
            nextMeta: "Bilingual phrase & pronunciation coach",
            nextHref: "/practice",
          });
          return;
        }

        const [r, planRes] = await Promise.all([
          apiRequest("/api/dashboard/readiness", { skipCache: true }).catch(() => null),
          apiRequest("/api/plan/today", { skipCache: true }).catch(() => null),
        ]);
        if (cancelled) return;
        const masteryEntries = Object.entries(r?.node_mastery || {});
        const totalAttempts = masteryEntries.reduce((acc, [, m]) => acc + (m?.attempts ?? 0), 0);
        const focus = masteryEntries.slice(0, 5).map(([nid, m]) => ({
          id: nid,
          name: nid.replace(/^(cs|aptitude|coding)_/, "").toUpperCase(),
          sub: `${m.attempts ?? 0} verified attempts`,
          pct: Math.round(m.mastery ?? 0),
        }));
        const planItems = planRes?.items || [];
        const planDone = planItems.filter((i) => i.status === "completed").length;
        const planMinutes = planItems.reduce((acc, i) => acc + (i.estimated_minutes || 0), 0);
        const firstPending = planItems.find((i) => i.status !== "completed") || planItems[0];
        setReadiness({
          score: Math.round(r?.readiness_score ?? 0),
          streak: r?.active_days_7d ?? 0,
          attempts: totalAttempts,
          planDone,
          planTotal: planItems.length,
          planMinutes,
          explanation: r?.explanation || "No attempts recorded yet",
          focus,
          nextTitle: firstPending
            ? `${(firstPending.activity_type || "Practice").replace(/_/g, " ")} (${firstPending.node_id || "Core"})`
            : "Start your first CS or Coding diagnostic",
          nextMeta: firstPending
            ? `${firstPending.estimated_minutes || 20} min · ${firstPending.reason || "Daily plan"}`
            : "400 CS MCQs & 60 coding tasks ready",
          nextHref: firstPending?.activity_type === "coding_practice" ? "/coding" : "/aptitude",
        });
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [activePack.pack_id, isAuthenticated]);

  const pickedCards =
    PICKED_BY_PACK[activePack.pack_id] || PICKED_BY_PACK.placement_engineering;
  const displayName = user?.name?.split(" ")[0] || "Learner";

  return (
    <AppShell>
      {loading || !readiness ? (
        <LoadingSkeleton rows={5} />
      ) : (
        <div className="space-y-7">
          {/* Page Greeting Header */}
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <div className="text-[10px] font-bold tracking-[1.2px] uppercase text-[#94A0AF]">
                {activePack.display_name} · {safetyProfile?.label}
              </div>
              <h1 className="text-2xl sm:text-[26px] font-semibold tracking-tight text-[var(--ink)] mt-1.5">
                Good afternoon, {displayName} <span className="text-[var(--signal)] text-lg">✳</span>
              </h1>
              <p className="text-xs text-[#8491A1] mt-1">
                Small, consistent steps make remarkable progress. Let&apos;s get into it.
              </p>
            </div>
            <Link
              href="/learning-plan"
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-[7px] text-xs font-semibold text-white transition-transform hover:-translate-y-0.5"
              style={{ background: "var(--accent)" }}
            >
              <Plus className="w-3.5 h-3.5" /> Plan a session
            </Link>
          </div>

          {/* Signature Prototype Deep-Navy Hero Card */}
          <div className="v-hero-card">
            <div className="relative z-10 flex flex-col justify-between">
              <div>
                <div className="text-[9px] font-bold tracking-[1.4px] uppercase text-[#82B7B2]">
                  YOUR LEARNING JOURNEY
                </div>
                <h2 className="font-display text-3xl sm:text-[34px] font-medium leading-[1.08] tracking-tight mt-3 mb-2.5 text-white">
                  You&apos;re closer than
                  <br />
                  you think.
                </h2>
                <p className="text-[11px] text-[#B9C7D2] leading-relaxed max-w-[260px] mb-4">
                  Keep your momentum going. One focused session today moves you forward.
                </p>
              </div>
              <div>
                <Link
                  href="/learning-plan"
                  className="inline-flex items-center gap-2.5 px-3.5 py-2.5 rounded-[7px] bg-white text-[#19364E] text-[11px] font-semibold hover:brightness-95 transition"
                >
                  Continue learning <ArrowUpRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>

            {/* Concentric Orbit Ring */}
            <div className="v-orbit-wrap">
              <div className="v-orbit" />
              <div className="v-orbit-inner" />
              <div className="v-orbit-core">
                <span className="font-display text-[32px] leading-none text-white">
                  {readiness.score}
                </span>
                <small className="text-[8px] tracking-[1px] uppercase text-[#A6C9C6] mt-1">
                  {activePack.labels.score_name.split(" ")[0]}
                </small>
              </div>
              <div className="v-orbit-tag top-4 right-2">{readiness.attempts} attempts</div>
              <div className="v-orbit-tag bottom-4 left-2">Live DB sync</div>
              <div className="v-orbit-dot" />
            </div>

            {/* Right Column Daily Plan + Next Up */}
            <div className="lg:border-l lg:border-white/15 lg:pl-6 flex flex-col justify-between relative z-10">
              <div>
                <div className="text-[9px] font-bold tracking-[1px] uppercase text-[#A4B8C5]">
                  TODAY&apos;S PLAN
                </div>
                <div className="text-2xl font-semibold text-white mt-1.5 mb-2">
                  {readiness.planDone}{" "}
                  <small className="text-xs font-normal text-[#A4B8C5]">
                    / {readiness.planTotal} tasks
                  </small>
                </div>
                <div className="h-1.5 rounded-full bg-[#345064] overflow-hidden mb-1.5">
                  <span
                    className="block h-full rounded-full bg-[#69BBA9] transition-all"
                    style={{
                      width: `${readiness.planTotal ? Math.round((readiness.planDone / readiness.planTotal) * 100) : 0}%`,
                    }}
                  />
                </div>
                <div className="text-[10px] text-[#A4B8C5]">
                  {readiness.planTotal
                    ? `${Math.round((readiness.planDone / readiness.planTotal) * 100)}% of today's plan · ${readiness.planMinutes}m estimated`
                    : "No tasks queued yet — generate a learning plan"}
                </div>
              </div>

              <div className="h-px bg-white/15 my-4" />

              <div className="flex items-center gap-2.5">
                <span className="w-8 h-8 rounded-[8px] bg-[#31566A] text-[#A9D7CE] grid place-items-center shrink-0">
                  <Code2 className="w-4 h-4" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="text-[8px] tracking-[0.8px] uppercase text-[#8EACB9]">NEXT UP</div>
                  <div className="text-xs font-semibold text-white truncate">{readiness.nextTitle}</div>
                  <div className="text-[10px] text-[#A4B8C5] truncate">{readiness.nextMeta}</div>
                </div>
                <Link
                  href={readiness.nextHref}
                  className="w-7 h-7 rounded-full bg-[#31566A] border border-[#426576] text-white grid place-items-center shrink-0 hover:brightness-110"
                  aria-label="Open next task"
                >
                  <ArrowUpRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          </div>

          {/* Section Row: Your Overview */}
          <div>
            <div className="flex items-center justify-between mb-3.5">
              <div>
                <h2 className="text-base font-semibold text-[var(--ink)]">Your overview</h2>
                <p className="text-xs text-[#8491A1]">Live telemetry computed from your saved backend submissions.</p>
              </div>
              <Link href="/assessment" className="text-xs font-semibold text-[var(--accent)] inline-flex items-center gap-1 hover:underline">
                View full report <ArrowUpRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
              {/* Stat 1 */}
              <article className="surface p-4 relative flex flex-col justify-between min-h-[136px]">
                <div className="flex items-center justify-between text-xs text-[#778597]">
                  <span>{activePack.labels.score_name}</span>
                  <span className="w-7 h-7 rounded-[8px] bg-[#E5EFF8] text-[#2876B9] grid place-items-center">
                    <Compass className="w-3.5 h-3.5" />
                  </span>
                </div>
                <div className="text-[26px] font-semibold text-[var(--ink)] tracking-tight">
                  {readiness.score}
                  {typeof readiness.score === "number" && (
                    <span className="text-xs font-normal text-[#98A3B0] ml-0.5">/100</span>
                  )}
                </div>
                <div className="text-[10px] text-[#8A96A5] truncate" title={readiness.explanation}>
                  {readiness.explanation}
                </div>
              </article>

              {/* Stat 2 */}
              <article className="surface p-4 relative flex flex-col justify-between min-h-[136px]">
                <div className="flex items-center justify-between text-xs text-[#778597]">
                  <span>Planned today</span>
                  <span className="w-7 h-7 rounded-[8px] bg-[#E1F3F0] text-[#159C87] grid place-items-center">
                    <Clock3 className="w-3.5 h-3.5" />
                  </span>
                </div>
                <div className="text-[26px] font-semibold text-[var(--ink)] tracking-tight">
                  {readiness.planMinutes} <span className="text-xs font-normal text-[#98A3B0]">min</span>
                </div>
                <div className="text-[10px] text-[#8A96A5]">
                  {readiness.planDone} of {readiness.planTotal} planned modules complete
                </div>
              </article>

              {/* Stat 3 */}
              <article className="surface p-4 flex flex-col justify-between min-h-[136px]">
                <div className="flex items-center justify-between text-xs text-[#778597]">
                  <span>Recorded attempts</span>
                  <span className="w-7 h-7 rounded-[8px] bg-[#F8F0E4] text-[#B78742] grid place-items-center">
                    <Code2 className="w-3.5 h-3.5" />
                  </span>
                </div>
                <div className="text-[26px] font-semibold text-[var(--ink)] tracking-tight">
                  {readiness.attempts}
                </div>
                <div className="text-[10px] text-[#8A96A5]">
                  Across {readiness.focus.length} skill areas tracked in DB
                </div>
              </article>

              {/* Stat 4 */}
              <article className="surface p-4 flex flex-col justify-between min-h-[136px]">
                <div className="flex items-center justify-between text-xs text-[#778597]">
                  <span>Active days (7d)</span>
                  <span className="w-7 h-7 rounded-[8px] bg-[#F8EBE8] text-[#B86A58] grid place-items-center">
                    <Flame className="w-3.5 h-3.5" />
                  </span>
                </div>
                <div className="text-[26px] font-semibold text-[var(--ink)] tracking-tight">
                  {readiness.streak} <span className="text-xs font-normal text-[#98A3B0]">days</span>
                </div>
                <div className="v-streak-dots" aria-label={`${readiness.streak} active days out of 7`}>
                  {["1", "2", "3", "4", "5", "6", "7"].map((d, idx) => (
                    <span key={d} className={idx < readiness.streak ? "done" : ""}>
                      D{d}
                    </span>
                  ))}
                </div>
              </article>
            </div>
          </div>

          {/* 2-Column Grid: Subject Mastery Chart + Focus Areas */}
          <div className="grid lg:grid-cols-[1.35fr_1fr] gap-4">
            <section className="surface p-5 flex flex-col justify-between">
              <div className="flex items-start justify-between mb-4">
                <div>
                  <h3 className="text-sm font-semibold text-[var(--ink)]">Subject mastery</h3>
                  <p className="text-[11px] text-[#8491A1]">Computed from your real backend submissions</p>
                </div>
                <span className="text-[10px] font-medium px-2.5 py-1 rounded-md border border-[var(--line)] text-[#7D8998]">
                  Live DB
                </span>
              </div>

              {readiness.focus.length === 0 ? (
                <EmptyState
                  title="No mastery data recorded yet"
                  description="Complete an Aptitude quiz, Coding problem, or Practice module to build your mastery profile."
                />
              ) : (
                <div className="h-[160px] flex gap-2 pt-2">
                  <div className="w-8 flex flex-col justify-between text-[10px] text-[#A7B0BB] pb-6">
                    <span>100%</span><span>75%</span><span>50%</span><span>25%</span><span>0%</span>
                  </div>
                  <div className="flex-1 flex items-end justify-around border-b border-[var(--line)] pb-1 gap-2">
                    {readiness.focus.map((item) => (
                      <div key={item.id} className="h-full flex flex-col items-center justify-end gap-1.5 min-w-[44px] max-w-[80px] flex-1">
                        <div className="flex-1 w-full flex flex-col items-center justify-end">
                          <span className="text-[10px] font-semibold text-[var(--ink-soft)] mb-1">{item.pct}%</span>
                          <div
                            className="w-7 rounded-t-[4px] transition-all"
                            style={{
                              height: `${Math.max(4, item.pct)}%`,
                              background: "var(--accent)",
                            }}
                          />
                        </div>
                        <span className="text-[10px] text-[#7D8998] truncate w-full text-center" title={item.name}>
                          {item.name}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </section>

            <section className="surface p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <h3 className="text-sm font-semibold text-[var(--ink)]">Focus areas</h3>
                    <p className="text-[11px] text-[#8491A1]">Skills ranked from your recorded attempts</p>
                  </div>
                  <MoreHorizontal className="w-4 h-4 text-[#8794A3]" />
                </div>

                {readiness.focus.length === 0 ? (
                  <p className="text-xs text-[var(--ink-soft)] py-6">
                    No attempts yet. Launch any module below to generate live skill focus insights.
                  </p>
                ) : (
                  <div className="space-y-4 mt-4">
                    {readiness.focus.slice(0, 3).map((item, idx) => {
                      const colors = [
                        { bg: "#EAF2F8", fg: "#397CAD", bar: "#6B9FC6" },
                        { bg: "#E5F3F0", fg: "#299784", bar: "#5CB4A3" },
                        { bg: "#F8F0E4", fg: "#B68B4F", bar: "#C7A36A" },
                      ][idx % 3];
                      return (
                        <div key={item.id} className="flex items-center gap-3">
                          <span
                            className="w-8 h-8 rounded-[8px] grid place-items-center shrink-0"
                            style={{ background: colors.bg, color: colors.fg }}
                          >
                            <MessagesSquare className="w-4 h-4" />
                          </span>
                          <div className="flex-1 min-w-0">
                            <div className="flex justify-between text-xs mb-1">
                              <span className="font-semibold text-[var(--ink)] truncate">{item.name}</span>
                              <span className="text-[#68788B] font-semibold">{item.pct}%</span>
                            </div>
                            <div className="text-[10px] text-[#9AA5B1] mb-1.5">{item.sub}</div>
                            <div className="h-1 bg-[#EEF2F5] rounded-full overflow-hidden">
                              <div className="h-full rounded-full" style={{ width: `${item.pct}%`, background: colors.bar }} />
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              <Link href="/learning-plan" className="text-xs font-semibold text-[var(--accent)] hover:underline mt-5 inline-flex items-center gap-1">
                Explore your learning plan →
              </Link>
            </section>
          </div>

          {/* 3-Column Recommendation Cards ("Picked for you") */}
          <div>
            <div className="flex items-center justify-between mb-3.5">
              <div>
                <h2 className="text-base font-semibold text-[var(--ink)]">Picked for you</h2>
                <p className="text-xs text-[#8491A1]">Curated around your goals and recent activity.</p>
              </div>
              <Link href="/practice" className="text-xs font-semibold text-[var(--accent)] inline-flex items-center gap-1 hover:underline">
                See all practice <ArrowUpRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="grid md:grid-cols-3 gap-3.5">
              {pickedCards.map((c) => (
                <article
                  key={c.title}
                  className="surface p-4 flex flex-col justify-between transition-all hover:-translate-y-0.5 hover:shadow-md"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <span className={`text-[9px] font-bold tracking-wider px-2 py-1 rounded ${c.tagClass}`}>
                        {c.tag}
                      </span>
                      <span className="text-[11px] text-[#9AA5B1]">{c.duration}</span>
                    </div>
                    <div className={`w-9 h-9 rounded-[10px] grid place-items-center my-3.5 text-base ${c.symbolClass}`}>
                      {c.symbol}
                    </div>
                    <h3 className="text-sm font-semibold text-[var(--ink)]">{c.title}</h3>
                    <p className="text-xs text-[#8C98A6] mt-1 leading-relaxed">{c.desc}</p>
                  </div>

                  <div className="flex items-center gap-2 mt-4 pt-3 border-t border-[#F0F2F4] text-[11px] text-[#98A3AF]">
                    <span className={`font-semibold px-2 py-0.5 rounded text-[10px] ${c.diffClass}`}>{c.diff}</span>
                    <span className="truncate flex-1">{c.topic}</span>
                    <Link
                      href={c.href}
                      className="w-6 h-6 rounded-full border border-[var(--line)] bg-white text-[#607186] grid place-items-center hover:border-[var(--accent)] hover:text-[var(--accent)]"
                      aria-label={`Open ${c.title}`}
                    >
                      <ArrowUpRight className="w-3 h-3" />
                    </Link>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}

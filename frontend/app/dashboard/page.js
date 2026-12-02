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
      symbol: "AI",
      symbolClass: "bg-[#EDF0F4] text-[#667F98]",
      title: "CBSE Maths Doubt Tutor",
      desc: "Ask step-by-step maths doubts inside a strictly scoped minor-safe room.",
      diff: "Safe Mode",
      diffClass: "bg-[#E7F4EF] text-[#2B967E]",
      topic: "Curriculum Scoped",
      href: "/coach",
    },
  ],
  adult_english: [
    {
      tag: "LANGUAGE BRIDGE",
      tagClass: "bg-[#E6F3F0] text-[#258E7C]",
      duration: "10 min",
      symbol: "EN",
      symbolClass: "bg-[#E5F3F0] text-[#299784]",
      title: "Phrase Coaching",
      desc: "Turn thoughts in Hindi or Kannada into clear Simple & Polite English.",
      diff: "Beginner",
      diffClass: "bg-[#E7F4EF] text-[#2B967E]",
      topic: "3 Languages Supported",
      href: "/practice",
    },
    {
      tag: "VOCABULARY",
      tagClass: "bg-[#EAF2F8] text-[#3B7BA8]",
      duration: "15 min",
      symbol: "VB",
      symbolClass: "bg-[#EAF2F8] text-[#367EAF]",
      title: "150 Everyday Cards",
      desc: "Build real workplace and travel vocabulary with audio pronunciation.",
      diff: "Easy",
      diffClass: "bg-[#E7F4EF] text-[#2B967E]",
      topic: "12 Lessons",
      href: "/practice",
    },
    {
      tag: "ROLE-PLAY",
      tagClass: "bg-[#EDF0F4] text-[#657B93]",
      duration: "15 min",
      symbol: "▤",
      symbolClass: "bg-[#EDF0F4] text-[#667F98]",
      title: "Gentle Spoken Check-In",
      desc: "Practise calm customer calls and workplace conversations with kind corrections.",
      diff: "Guided",
      diffClass: "bg-[#EDF0F4] text-[#687D93]",
      topic: "No Penalties",
      href: "/coach",
    },
  ],
};

export default function DashboardPage() {
  const { hydrated, activePack, user, isAuthenticated, safetyProfile, t } = useApp();
  const [readiness, setReadiness] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!hydrated || !isAuthenticated) return;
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
  }, [hydrated, activePack.pack_id, isAuthenticated]);

  const pickedCards =
    PICKED_BY_PACK[activePack.pack_id] || PICKED_BY_PACK.placement_engineering;
  const displayName = user?.name?.split(" ")[0] || "Learner";

  return (
    <AppShell>
      {loading || !readiness ? (
        <LoadingSkeleton rows={5} />
      ) : (
        <div className="flex-1 flex flex-col justify-between gap-6">
          {/* Page Greeting Header */}
          <div className="flex flex-wrap items-end justify-between gap-4 pb-4 border-b border-[var(--line)]">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                {activePack.display_name} · {safetyProfile?.label}
              </div>
              <h1 className="text-2xl sm:text-[28px] font-semibold tracking-tight text-[var(--ink)] mt-1">
                {t("dash.greeting", "Good afternoon")}, {displayName}
              </h1>
              <p className="text-xs sm:text-sm text-[var(--ink-soft)] mt-1">
                {t("dash.subtitle", "Small, consistent steps build steady progress across your learning plan.")}
              </p>
            </div>
            <Link
              href="/learning-plan"
              className="btn-wipe inline-flex items-center gap-1.5 px-4 py-2.5 text-xs font-semibold text-white bg-[var(--ink)] border border-[var(--ink)]"
            >
              <span className="inline-flex items-center gap-1.5"><Plus className="w-3.5 h-3.5" /> {t("dash.plan_session", "Plan a session")}</span>
            </Link>
          </div>

          {/* Learning Journey Banner */}
          <div className="v-hero-card">
            <div className="relative z-10 flex flex-col justify-between">
              <div>
                <div className="text-[11px] font-medium uppercase tracking-wider text-[#A4B8C5]">
                  {t("dash.journey", "Learning Journey")}
                </div>
                <h2 className="font-display text-2xl sm:text-[32px] font-semibold leading-[1.1] tracking-tight mt-2.5 mb-2 text-white">
                  {t("dash.hero_title_1", "You're closer than")}
                  <br />
                  {t("dash.hero_title_2", "you think.")}
                </h2>
                <p className="text-xs text-[#B9C7D2] leading-relaxed max-w-[280px] mb-4">
                  {t("dash.hero_desc", "One focused session updates your mastery progress cleanly.")}
                </p>
              </div>
              <div>
                <Link
                  href="/learning-plan"
                  className="inline-flex items-center gap-2 px-4 py-2.5 bg-white text-[var(--ink)] text-xs font-semibold hover:bg-[var(--accent-soft)] transition"
                >
                  {t("dash.continue_learning", "Continue learning")} <ArrowUpRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>

            {/* Tabular Readiness Readout */}
            <div className="flex flex-col justify-between border-l border-white/15 pl-6 max-lg:border-l-0 max-lg:pl-0 max-lg:pt-6">
              <div className="text-[11px] uppercase tracking-wider text-[#A4B8C5]">{activePack.labels.score_name}</div>
              <div className="my-3">
                <div className="text-5xl font-semibold tnum text-white leading-none">
                  {readiness.score}
                  {typeof readiness.score === "number" && (
                    <span className="text-base font-normal text-[#A4B8C5] ml-1">/100</span>
                  )}
                </div>
                <div className="text-xs text-[#82B7B2] mt-2 tnum">
                  {readiness.attempts} recorded attempts
                </div>
              </div>
              <div className="h-1.5 bg-white/15 w-full">
                <div
                  className="h-full transition-all"
                  style={{
                    width: `${typeof readiness.score === "number" ? Math.min(100, readiness.score) : 50}%`,
                    background: activePack.accent_color,
                  }}
                />
              </div>
            </div>

            {/* Today's Plan & Next Up */}
            <div className="lg:border-l lg:border-white/15 lg:pl-6 max-lg:pt-6 flex flex-col justify-between relative z-10">
              <div>
                <div className="text-[11px] uppercase tracking-wider text-[#A4B8C5]">
                  {t("dash.todays_plan", "Today's Plan")}
                </div>
                <div className="text-2xl font-semibold tnum text-white mt-1.5 mb-2">
                  {readiness.planDone}{" "}
                  <small className="text-xs font-normal text-[#A4B8C5]">
                    / {readiness.planTotal} tasks
                  </small>
                </div>
                <div className="h-1.5 bg-white/15 overflow-hidden mb-1.5">
                  <span
                    className="block h-full bg-[#159C87] transition-all"
                    style={{
                      width: `${readiness.planTotal ? Math.round((readiness.planDone / readiness.planTotal) * 100) : 0}%`,
                    }}
                  />
                </div>
                <div className="text-[11px] text-[#B9C7D2] tnum">
                  {readiness.planTotal
                    ? `${Math.round((readiness.planDone / readiness.planTotal) * 100)}% complete · ${readiness.planMinutes}m estimated`
                    : "No tasks queued yet"}
                </div>
              </div>

              <div className="h-px bg-white/15 my-4" />

              <div className="flex items-center gap-2.5">
                <span className="w-8 h-8 bg-[#2876B9]/30 border border-white/20 text-white grid place-items-center shrink-0">
                  <Code2 className="w-4 h-4" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="text-[10px] uppercase tracking-wider text-[#A4B8C5]">{t("dash.next_up", "Next Up")}</div>
                  <div className="text-xs font-semibold text-white truncate">{readiness.nextTitle}</div>
                  <div className="text-[11px] text-[#B9C7D2] truncate">{readiness.nextMeta}</div>
                </div>
                <Link
                  href={readiness.nextHref}
                  className="w-8 h-8 border border-white/30 bg-white/10 text-white grid place-items-center shrink-0 hover:bg-white hover:text-[var(--ink)] transition"
                  aria-label="Open next task"
                >
                  <ArrowUpRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          </div>

          {/* Section Row: Overview KPIs */}
          <div>
            <div className="flex items-center justify-between pb-2.5 mb-3.5 border-b border-[var(--ink)]">
              <div className="flex items-baseline gap-3">
                <h2 className="text-sm font-semibold uppercase tracking-wider text-[var(--ink)]">{t("dash.overview", "Overview")}</h2>
                <span className="text-xs text-[var(--ink-soft)] hidden sm:inline">{t("dash.overview_sub", "Measured from your submitted work")}</span>
              </div>
              <Link href="/assessment" className="u-anim text-xs font-semibold text-[var(--accent)] inline-flex items-center gap-1">
                {t("dash.view_report", "View full report")} <ArrowUpRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
              {/* Stat 1 */}
              <article className="surface-strong p-4 flex flex-col justify-between min-h-[120px]">
                <div className="flex items-center justify-between text-xs font-medium text-[var(--ink-soft)]">
                  <span>{activePack.labels.score_name}</span>
                  <Compass className="w-4 h-4 text-[var(--accent)]" />
                </div>
                <div className="text-3xl font-semibold tnum text-[var(--ink)] tracking-tight my-1.5">
                  {readiness.score}
                  {typeof readiness.score === "number" && (
                    <span className="text-xs font-normal text-[var(--ink-soft)] ml-0.5">/100</span>
                  )}
                </div>
                <div className="text-[11px] text-[var(--ink-soft)] truncate" title={readiness.explanation}>
                  {readiness.explanation}
                </div>
              </article>

              {/* Stat 2 */}
              <article className="surface-strong p-4 flex flex-col justify-between min-h-[120px]">
                <div className="flex items-center justify-between text-xs font-medium text-[var(--ink-soft)]">
                  <span>{t("dash.planned_today", "Planned Today")}</span>
                  <Clock3 className="w-4 h-4 text-[var(--signal)]" />
                </div>
                <div className="text-3xl font-semibold tnum text-[var(--ink)] tracking-tight my-1.5">
                  {readiness.planMinutes} <span className="text-xs font-normal text-[var(--ink-soft)]">min</span>
                </div>
                <div className="text-[11px] text-[var(--ink-soft)] tnum">
                  {readiness.planDone} of {readiness.planTotal} modules completed
                </div>
              </article>

              {/* Stat 3 */}
              <article className="surface-strong p-4 flex flex-col justify-between min-h-[120px]">
                <div className="flex items-center justify-between text-xs font-medium text-[var(--ink-soft)]">
                  <span>{t("dash.recorded_attempts", "Recorded Attempts")}</span>
                  <Code2 className="w-4 h-4 text-[#4A6FA0]" />
                </div>
                <div className="text-3xl font-semibold tnum text-[var(--ink)] tracking-tight my-1.5">
                  {readiness.attempts}
                </div>
                <div className="text-[11px] text-[var(--ink-soft)] tnum">
                  Across {readiness.focus.length} active skill areas
                </div>
              </article>

              {/* Stat 4 */}
              <article className="surface-strong p-4 flex flex-col justify-between min-h-[120px]">
                <div className="flex items-center justify-between text-xs font-medium text-[var(--ink-soft)]">
                  <span>{t("dash.active_days", "Active Days (7d)")}</span>
                  <Flame className="w-4 h-4 text-[var(--signal)]" />
                </div>
                <div className="text-3xl font-semibold tnum text-[var(--ink)] tracking-tight my-1.5">
                  {readiness.streak} <span className="text-xs font-normal text-[var(--ink-soft)]">days</span>
                </div>
                <div className="grid grid-cols-7 gap-1 pt-1" aria-label={`${readiness.streak} active days out of 7`}>
                  {["1", "2", "3", "4", "5", "6", "7"].map((d, idx) => (
                    <span
                      key={d}
                      className={`h-6 grid place-items-center text-[10px] font-semibold tnum border ${
                        idx < readiness.streak
                          ? "bg-[var(--signal)] border-[var(--signal)] text-white"
                          : "bg-[var(--paper)] border-[var(--line)] text-[var(--ink-soft)]"
                      }`}
                    >
                      D{d}
                    </span>
                  ))}
                </div>
              </article>
            </div>
          </div>

          {/* 2-Column Grid: Subject Mastery + Focus Areas */}
          <div className="grid lg:grid-cols-[1.35fr_1fr] gap-4 flex-1 items-stretch">
            <section className="surface-strong p-5 flex flex-col justify-between">
              <div className="flex items-start justify-between pb-3 mb-4 border-b border-[var(--line)]">
                <div>
                  <h3 className="text-sm font-semibold text-[var(--ink)]">{t("dash.subject_mastery", "Subject Mastery")}</h3>
                  <p className="text-xs text-[var(--ink-soft)]">{t("dash.subject_mastery_sub", "Performance across attempted modules")}</p>
                </div>
                <span className="text-[11px] font-medium px-2 py-0.5 border border-[var(--line)] bg-[var(--paper)] text-[var(--ink-soft)]">
                  {t("dash.saved_progress", "Saved Progress")}
                </span>
              </div>

              {readiness.focus.length === 0 ? (
                <div className="flex-1 flex items-center justify-center">
                  <EmptyState
                    title="No mastery data recorded yet"
                    description={
                      activePack.pack_id === "placement_engineering"
                        ? "Complete an Aptitude quiz, Coding problem, or Mock Interview to build your mastery profile."
                        : activePack.pack_id === "school_revision"
                        ? "Complete a CBSE Maths quiz or Practice lesson to build your mastery profile."
                        : "Complete an English lesson, Vocabulary card, or Regional Bridge drill to build your fluency profile."
                    }
                  />
                </div>
              ) : (
                <div className="h-[170px] flex gap-2 pt-2 mt-auto">
                  <div className="w-8 flex flex-col justify-between text-[10px] tnum text-[var(--ink-soft)] pb-6">
                    <span>100%</span><span>75%</span><span>50%</span><span>25%</span><span>0%</span>
                  </div>
                  <div className="flex-1 flex items-end justify-around border-b border-[var(--ink)] pb-1 gap-2">
                    {readiness.focus.map((item) => (
                      <div key={item.id} className="h-full flex flex-col items-center justify-end gap-1.5 min-w-[44px] max-w-[80px] flex-1">
                        <div className="flex-1 w-full flex flex-col items-center justify-end">
                          <span className="text-[10px] font-semibold tnum text-[var(--ink)] mb-1">{item.pct}%</span>
                          <div
                            className="w-7 transition-all"
                            style={{
                              height: `${Math.max(4, item.pct)}%`,
                              background: "var(--accent)",
                            }}
                          />
                        </div>
                        <span className="text-[10px] text-[var(--ink-soft)] truncate w-full text-center" title={item.name}>
                          {item.name}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </section>

            <section className="surface-strong p-5 flex flex-col justify-between">
              <div className="flex-1">
                <div className="flex items-start justify-between pb-3 mb-3 border-b border-[var(--line)]">
                  <div>
                    <h3 className="text-sm font-semibold text-[var(--ink)]">{t("dash.focus_areas", "Focus Areas")}</h3>
                    <p className="text-xs text-[var(--ink-soft)]">{t("dash.focus_areas_sub", "Skills ranked from recorded attempts")}</p>
                  </div>
                  <MoreHorizontal className="w-4 h-4 text-[var(--ink-soft)]" />
                </div>

                {readiness.focus.length === 0 ? (
                  <p className="text-xs text-[var(--ink-soft)] py-8">
                    No attempts yet. Launch any recommended module below to build your focus summary.
                  </p>
                ) : (
                  <div className="space-y-4 mt-4">
                    {readiness.focus.slice(0, 3).map((item, idx) => {
                      const colors = [
                        { bg: "var(--accent-soft)", fg: "var(--accent)", bar: "var(--accent)" },
                        { bg: "var(--signal-soft)", fg: "var(--signal)", bar: "var(--signal)" },
                        { bg: "var(--pack-english-soft)", fg: "var(--pack-english)", bar: "var(--pack-english)" },
                      ][idx % 3];
                      return (
                        <div key={item.id} className="flex items-center gap-3">
                          <span
                            className="w-8 h-8 grid place-items-center shrink-0 border border-[var(--line)]"
                            style={{ background: colors.bg, color: colors.fg }}
                          >
                            <MessagesSquare className="w-4 h-4" />
                          </span>
                          <div className="flex-1 min-w-0">
                            <div className="flex justify-between text-xs mb-1">
                              <span className="font-semibold text-[var(--ink)] truncate">{item.name}</span>
                              <span className="text-[var(--ink)] font-semibold tnum">{item.pct}%</span>
                            </div>
                            <div className="text-[11px] text-[var(--ink-soft)] mb-1.5">{item.sub}</div>
                            <div className="h-1.5 bg-[var(--paper)] border border-[var(--line)] overflow-hidden">
                              <div className="h-full" style={{ width: `${item.pct}%`, background: colors.bar }} />
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              <Link href="/learning-plan" className="u-anim text-xs font-semibold text-[var(--accent)] mt-5 inline-flex items-center gap-1 self-start">
                {t("dash.explore_plan", "Explore your learning plan")} →
              </Link>
            </section>
          </div>

          {/* 3-Column Recommendation Cards */}
          <div>
            <div className="flex items-center justify-between pb-2.5 mb-3.5 border-b border-[var(--ink)]">
              <div className="flex items-baseline gap-3">
                <h2 className="text-sm font-semibold uppercase tracking-wider text-[var(--ink)]">{t("dash.recommended_next", "Recommended Next")}</h2>
                <span className="text-xs text-[var(--ink-soft)] hidden sm:inline">{t("dash.recommended_sub", "Structured modules ready to launch")}</span>
              </div>
              <Link
                href={activePack.pack_id === "placement_engineering" ? "/aptitude" : "/practice"}
                className="u-anim text-xs font-semibold text-[var(--accent)] inline-flex items-center gap-1"
              >
                {t("dash.see_all_practice", "See all practice")} <ArrowUpRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="grid md:grid-cols-3 gap-4">
              {pickedCards.map((c) => (
                <article
                  key={c.title}
                  className="surface-strong p-5 flex flex-col justify-between transition-colors hover:bg-[var(--accent-soft)]/35"
                >
                  <div>
                    <div className="flex items-center justify-between pb-3 border-b border-[var(--line)]">
                      <span className={`text-[10px] font-bold tracking-wider px-2 py-0.5 ${c.tagClass}`}>
                        {c.tag}
                      </span>
                      <span className="text-[11px] tnum text-[var(--ink-soft)]">{c.duration}</span>
                    </div>
                    <h3 className="text-base font-semibold text-[var(--ink)] mt-4">{c.title}</h3>
                    <p className="text-xs text-[var(--ink-soft)] mt-1.5 leading-relaxed">{c.desc}</p>
                  </div>

                  <div className="flex items-center gap-2 mt-5 pt-3 border-t border-[var(--line)] text-xs text-[var(--ink-soft)]">
                    <span className={`font-semibold px-2 py-0.5 text-[10px] ${c.diffClass}`}>{c.diff}</span>
                    <span className="truncate flex-1">{c.topic}</span>
                    <Link
                      href={c.href}
                      className="w-7 h-7 border border-[var(--ink)] bg-white text-[var(--ink)] grid place-items-center hover:bg-[var(--ink)] hover:text-white transition-colors"
                      aria-label={`Open ${c.title}`}
                    >
                      <ArrowUpRight className="w-3.5 h-3.5" />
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

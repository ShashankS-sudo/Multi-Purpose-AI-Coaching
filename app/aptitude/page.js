"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Clock,
  CheckCircle2,
  XCircle,
  Sparkles,
  ArrowRight,
  Code2,
  BrainCircuit,
  Sigma,
  ArrowUpRight,
  Layers,
} from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { PACKS, isRouteSupportedForPack } from "@/config/packs";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { LoadingSkeleton, EmptyState } from "@/components/ui/Feedback";

const BANKS = [
  {
    id: "cs_fundamentals",
    packId: "placement_engineering",
    packLabel: PACKS.placement_engineering.display_name,
    eyebrow: "Technical Foundations",
    title: "CS Fundamentals",
    label: "CS Fundamentals (400)",
    subtitle: "DSA, OS, DBMS, Networks & Architecture across 8 core subjects",
    totalCount: 400,
    accent: "var(--pack-placement)",
    soft: "var(--pack-placement-soft)",
    icon: Code2,
    base: "/api/cs/questions",
    check: "/api/cs/check",
  },
  {
    id: "aptitude",
    packId: "placement_engineering",
    packLabel: PACKS.placement_engineering.display_name,
    eyebrow: "Aptitude & Reasoning",
    title: "Quantitative / Logical / Verbal",
    label: "Quantitative / Logical / Verbal (300)",
    subtitle: "Numerical problem solving, analytical deduction & verbal reasoning",
    totalCount: 300,
    accent: "var(--signal)",
    soft: "var(--signal-soft)",
    icon: BrainCircuit,
    base: "/api/aptitude/questions?limit=30",
    check: "/api/aptitude/check",
  },
  {
    id: "school",
    packId: "school_revision",
    packLabel: PACKS.school_revision.display_name,
    eyebrow: "School Revision",
    title: "CBSE Class 9–10 Mathematics",
    label: "CBSE Class 9–10 Mathematics (60)",
    subtitle: "Real numbers, quadratics, triangles, trigonometry & mensuration",
    totalCount: 60,
    accent: "var(--pack-english)",
    soft: "var(--pack-english-soft)",
    icon: Sigma,
    base: "/api/school/overview",
    check: "/api/school/check",
  },
];

const CS_SUBJECTS = [
  { id: "all", label: "All 8 Subjects (400)" },
  ...(PACKS.placement_engineering.taxonomy.cs_fundamentals || []).map((s) => ({
    id: s.id,
    label: `${s.label} (${s.count})`,
  })),
];

function normalizeQ(raw) {
  const optsRaw = raw.options;
  let options = [];
  let keys = [];
  if (Array.isArray(optsRaw)) {
    options = optsRaw.map((o) => (typeof o === "string" ? o : o.text ?? String(o)));
    keys = optsRaw.map((o, i) =>
      typeof o === "object" && o.key ? o.key : ["A", "B", "C", "D"][i] ?? String(i)
    );
  } else if (optsRaw && typeof optsRaw === "object") {
    for (const [k, v] of Object.entries(optsRaw)) {
      keys.push(k);
      options.push(`${k}. ${v}`);
    }
  }
  return {
    id: raw.id,
    topic: raw.subject || raw.chapter || raw.node_id || "Practice",
    difficulty: raw.difficulty || "medium",
    stem: raw.stem || raw.question || "",
    options,
    keys,
  };
}

export default function AptitudePage() {
  const { hydrated, isAuthenticated, activePack, switchPack, notify } = useApp();
  const routeSupported = isRouteSupportedForPack(activePack.pack_id, "/aptitude");

  const [bankId, setBankId] = useState(() =>
    activePack.pack_id === "school_revision" ? "school" : "cs_fundamentals"
  );
  const [subject, setSubject] = useState("all");
  const [difficulty, setDifficulty] = useState("all");
  const [questions, setQuestions] = useState([]);
  const [idx, setIdx] = useState(0);
  const [chosen, setChosen] = useState(null);
  const [result, setResult] = useState(null);
  const [explanation, setExplanation] = useState("");
  const [loading, setLoading] = useState(true);
  const [explaining, setExplaining] = useState(false);
  const [checking, setChecking] = useState(false);
  const [timed, setTimed] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [history, setHistory] = useState({ correct: 0, total: 0 });

  // Keep selected category synchronized whenever user switches active pack from navbar.
  useEffect(() => {
    if (activePack.pack_id === "school_revision") {
      setBankId((prev) => (prev === "school" ? prev : "school"));
    } else if (activePack.pack_id === "placement_engineering") {
      setBankId((prev) => (prev === "school" ? "cs_fundamentals" : prev));
    }
  }, [activePack.pack_id]);

  const bank = BANKS.find((b) => b.id === bankId) || BANKS[0];
  const ActiveIcon = bank.icon;

  function handleSelectCategory(targetBank) {
    if (targetBank.packId && activePack.pack_id !== targetBank.packId) {
      switchPack(targetBank.packId);
    }
    setBankId(targetBank.id);
  }

  useEffect(() => {
    if (!hydrated || !isAuthenticated || !routeSupported) {
      setQuestions([]);
      setLoading(false);
      return;
    }

    let active = true;
    setLoading(true);
    setQuestions([]);
    setIdx(0);
    setChosen(null);
    setResult(null);
    setExplanation("");

    let endpoint = bank.base;
    if (bankId === "cs_fundamentals") {
      const p = new URLSearchParams({ limit: "50" });
      if (subject !== "all") p.set("node_id", subject);
      if (difficulty !== "all") p.set("difficulty", difficulty);
      endpoint = `${bank.base}?${p.toString()}`;
    }

    apiRequest(endpoint)
      .then((res) => {
        if (!active) return;
        let list = (res?.questions || []).map(normalizeQ);
        if (bankId !== "cs_fundamentals" && difficulty !== "all") {
          list = list.filter((q) => q.difficulty === difficulty);
        }
        setQuestions(list);
      })
      .catch(() => {
        if (!active) return;
        setQuestions([]);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [hydrated, isAuthenticated, routeSupported, bankId, subject, difficulty, bank.base]);

  useEffect(() => {
    if (!timed) return;
    const t = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [timed]);

  const q = questions[idx];

  async function submitCheck() {
    if (!q || !chosen || checking) return;
    setChecking(true);
    try {
      const res = await apiRequest(bank.check, {
        method: "POST",
        body: { question_id: q.id, chosen_option: chosen },
      });
      const isCorrect = Boolean(res?.is_correct ?? res?.correct);
      setResult({
        correct: isCorrect,
        correct_option: res?.correct_option,
        explanation: res?.explanation,
      });
      setHistory((h) => ({
        correct: h.correct + (isCorrect ? 1 : 0),
        total: h.total + 1,
      }));
    } catch {
      notify("Unable to validate answer with server right now.", "error");
    } finally {
      setChecking(false);
    }
  }

  async function requestExplain() {
    if (!q || explaining) return;
    setExplaining(true);
    try {
      const res = await apiRequest("/api/practice/explain", {
        method: "POST",
        body: { source: bankId, question_id: q.id },
      });
      setExplanation(
        [res?.summary, ...(res?.steps || [])].filter(Boolean).join("\n• ") ||
          "Review step by step."
      );
    } catch {
      notify("Unable to generate explanation right now.", "error");
    } finally {
      setExplaining(false);
    }
  }

  // Graceful module-access guard when a non-aptitude package (e.g. Adult English) is active.
  if (!routeSupported) {
    return (
      <AppShell>
        <div className="space-y-6">
          <PageHeader
            badge={<Badge tone="neutral">Package Boundary · {activePack.display_name}</Badge>}
            title="Aptitude & Mathematics Modules"
            subtitle="Your current package focuses on English communication rather than quantitative or CS problem banks."
          />

          <div
            className="surface-strong p-6 sm:p-8 max-w-3xl space-y-5"
            style={{ borderTop: "3px solid var(--pack-english)" }}
          >
            <div className="flex items-start gap-4">
              <span
                className="w-10 h-10 border grid place-items-center shrink-0"
                style={{
                  background: "var(--pack-english-soft)",
                  borderColor: "var(--pack-english)",
                  color: "var(--pack-english)",
                }}
              >
                <Layers className="w-5 h-5" />
              </span>
              <div className="space-y-1.5">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[var(--pack-english)]">
                  Adult English Package Active
                </div>
                <h2 className="text-lg font-semibold text-[var(--ink)]">
                  Aptitude &amp; Mathematics belong to Placement Engineering and School Revision
                </h2>
                <p className="text-xs sm:text-sm text-[var(--ink-soft)] leading-relaxed">
                  English lessons and bilingual practice remain in{" "}
                  <span className="font-medium text-[var(--ink)]">Adult English</span>. To access
                  CS Fundamentals (400), Quantitative / Logical / Verbal (300), or CBSE Class 9–10
                  Mathematics (60), switch to the corresponding learning package below.
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2.5 pt-2 border-t border-[var(--line)]">
              <Button
                variant="primary"
                size="sm"
                onClick={() => {
                  switchPack("placement_engineering");
                  setBankId("cs_fundamentals");
                  notify("Switched to Placement Engineering", "success");
                }}
              >
                <Code2 className="w-3.5 h-3.5" />
                <span>Switch to Placement Engineering</span>
              </Button>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  switchPack("school_revision");
                  setBankId("school");
                  notify("Switched to School Revision", "success");
                }}
              >
                <Sigma className="w-3.5 h-3.5" />
                <span>Switch to School Revision (CBSE Maths)</span>
              </Button>
              <Link
                href="/practice"
                className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-[var(--pack-english)] hover:underline ml-auto"
              >
                Open Adult English Practice <ArrowUpRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={
            <div className="flex flex-wrap items-center gap-2">
              <span
                className="inline-flex items-center gap-1.5 px-2.5 py-0.5 text-[11px] font-semibold border"
                style={{
                  background: bank.soft,
                  borderColor: bank.accent,
                  color: bank.accent,
                }}
              >
                {bank.packLabel}
              </span>
              <Badge tone="neutral">Deterministic Grading</Badge>
              <Badge tone="neutral">
                Score: {history.correct}/{history.total}
              </Badge>
            </div>
          }
          title="Aptitude, CS & Mathematics"
          subtitle="Three dedicated problem banks — CS core subjects, placement reasoning, and CBSE Class 9–10 revision — backed by server answer keys."
          actions={
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant={timed ? "brand" : "secondary"}
                onClick={() => {
                  setTimed((t) => !t);
                  setElapsed(0);
                }}
              >
                <Clock className="w-3.5 h-3.5" /> {timed ? `Timed ${elapsed}s` : "Enable Timer"}
              </Button>
            </div>
          }
        />

        {/* Three Distinct Learning Category Selectors */}
        <div
          role="tablist"
          aria-label="Aptitude Question Categories"
          className="grid grid-cols-1 md:grid-cols-3 gap-3.5"
        >
          {BANKS.map((cat) => {
            const Icon = cat.icon;
            const active = cat.id === bankId;
            return (
              <button
                key={cat.id}
                role="tab"
                type="button"
                aria-selected={active}
                onClick={() => handleSelectCategory(cat)}
                className={`focus-ring focus:outline-none text-left p-4 bg-[var(--paper-raised)] border transition-colors cursor-pointer flex flex-col justify-between gap-3 ${
                  active
                    ? "border-[var(--ink)]"
                    : "border-[var(--line)] hover:border-[var(--ink-soft)] hover:bg-white"
                }`}
                style={{
                  borderTopWidth: "3px",
                  borderTopColor: active ? cat.accent : "var(--line)",
                }}
              >
                <div className="flex items-start justify-between gap-3">
                  <span
                    className="w-9 h-9 border grid place-items-center shrink-0 transition-colors"
                    style={{
                      background: active ? cat.soft : "var(--paper)",
                      borderColor: active ? cat.accent : "var(--line)",
                      color: active ? cat.accent : "var(--ink-soft)",
                    }}
                  >
                    <Icon className="w-4 h-4" />
                  </span>
                  <div className="text-right">
                    <div className="text-xl font-semibold tnum leading-none text-[var(--ink)]">
                      {cat.totalCount}
                    </div>
                    <div className="text-[10px] font-medium uppercase tracking-wider text-[var(--ink-soft)] mt-1">
                      Questions
                    </div>
                  </div>
                </div>

                <div>
                  <div
                    className="text-[10px] font-semibold uppercase tracking-wider"
                    style={{ color: active ? cat.accent : "var(--ink-soft)" }}
                  >
                    {cat.eyebrow}
                  </div>
                  <h2 className="text-sm sm:text-base font-semibold tracking-tight text-[var(--ink)] mt-0.5">
                    {cat.title}
                  </h2>
                  <p className="text-xs text-[var(--ink-soft)] leading-snug mt-1">
                    {cat.subtitle}
                  </p>
                </div>

                <div className="pt-2.5 border-t border-[var(--line)] flex items-center justify-between gap-2 text-[11px]">
                  <span className="text-[var(--ink-soft)] font-medium truncate">
                    {cat.packLabel}
                  </span>
                  {active ? (
                    <span
                      className="inline-flex items-center gap-1.5 font-semibold shrink-0"
                      style={{ color: cat.accent }}
                    >
                      <span
                        className="w-1.5 h-1.5 shrink-0"
                        style={{ background: cat.accent }}
                      />
                      Active
                    </span>
                  ) : (
                    <span className="text-[var(--ink-soft)] font-medium shrink-0">
                      Select &rarr;
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>

        {/* Active Category Header Strip + Filters */}
        <div
          className="surface-strong p-3.5 sm:p-4 flex flex-wrap items-center justify-between gap-3"
          style={{ borderLeft: `3px solid ${bank.accent}` }}
        >
          <div className="flex items-center gap-3 min-w-0">
            <span
              className="w-8 h-8 border grid place-items-center shrink-0"
              style={{
                background: bank.soft,
                borderColor: bank.accent,
                color: bank.accent,
              }}
            >
              <ActiveIcon className="w-4 h-4" />
            </span>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className="text-[10px] font-semibold uppercase tracking-wider"
                  style={{ color: bank.accent }}
                >
                  {bank.eyebrow}
                </span>
                <span className="text-[var(--line)]">/</span>
                <span className="text-[11px] font-medium text-[var(--ink-soft)]">
                  {bank.packLabel}
                </span>
              </div>
              <div className="text-sm font-semibold text-[var(--ink)] truncate">
                {bank.label}
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {bankId === "cs_fundamentals" && (
              <select
                aria-label="CS Subject Filter"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="h-8 border border-[var(--line)] bg-[var(--paper-raised)] px-2.5 text-xs font-medium text-[var(--ink)]"
              >
                {CS_SUBJECTS.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
              </select>
            )}

            <div className="inline-flex items-center gap-1 p-1 bg-[var(--paper)] border border-[var(--line)]">
              {["all", "easy", "medium", "hard"].map((d) => {
                const selected = difficulty === d;
                return (
                  <button
                    key={d}
                    type="button"
                    onClick={() => setDifficulty(d)}
                    className="px-2.5 py-1 text-xs capitalize font-medium cursor-pointer transition-colors"
                    style={
                      selected
                        ? {
                            background: bank.soft,
                            color: bank.accent,
                            fontWeight: 600,
                          }
                        : { color: "var(--ink-soft)" }
                    }
                  >
                    {d}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {loading ? (
          <LoadingSkeleton rows={4} />
        ) : !q ? (
          <EmptyState
            title="No questions matched filters"
            description="Try resetting the difficulty or subject filter."
          />
        ) : (
          <div className="grid lg:grid-cols-12 gap-6">
            <div
              className="lg:col-span-8 surface p-6 space-y-5"
              style={{ borderTop: `2px solid ${bank.accent}` }}
            >
              <div className="flex items-center justify-between text-xs text-[var(--ink-soft)]">
                <span className="font-semibold" style={{ color: bank.accent }}>
                  {q.topic}
                </span>
                <span className="uppercase tnum">
                  {q.difficulty} · Question {idx + 1} of {questions.length}
                </span>
              </div>

              <h2 className="text-base sm:text-lg font-medium text-[var(--ink)] leading-relaxed">
                {q.stem}
              </h2>

              <div className="space-y-2.5">
                {q.options.map((opt, i) => {
                  const key = q.keys[i];
                  const selected = chosen === key;
                  const isCorrectOpt = result?.correct_option === key;
                  return (
                    <button
                      key={key}
                      type="button"
                      disabled={Boolean(result)}
                      onClick={() => setChosen(key)}
                      className="tap-target focus-ring w-full text-left px-4 py-3 border text-sm transition-colors cursor-pointer"
                      style={{
                        borderColor: result
                          ? isCorrectOpt
                            ? "var(--signal)"
                            : selected
                            ? "var(--danger)"
                            : "var(--line)"
                          : selected
                          ? bank.accent
                          : "var(--line)",
                        background: result
                          ? isCorrectOpt
                            ? "var(--signal-soft)"
                            : selected
                            ? "var(--danger-soft)"
                            : "var(--paper-raised)"
                          : selected
                          ? bank.soft
                          : "var(--paper-raised)",
                      }}
                    >
                      {opt}
                    </button>
                  );
                })}
              </div>

              <div className="flex flex-wrap gap-2.5 pt-2">
                <Button
                  variant="brand"
                  disabled={!chosen || Boolean(result)}
                  loading={checking}
                  onClick={submitCheck}
                >
                  Check Answer
                </Button>
                <Button variant="secondary" loading={explaining} onClick={requestExplain}>
                  <Sparkles className="w-3.5 h-3.5 text-[var(--signal)]" /> Explain Step-by-Step
                </Button>
                {idx < questions.length - 1 && (
                  <Button
                    variant="tertiary"
                    onClick={() => {
                      setIdx((i) => i + 1);
                      setChosen(null);
                      setResult(null);
                      setExplanation("");
                    }}
                  >
                    Next Question <ArrowRight className="w-3.5 h-3.5" />
                  </Button>
                )}
              </div>

              {result && (
                <div
                  className="p-4 text-xs sm:text-sm space-y-1"
                  style={{
                    background: result.correct ? "var(--signal-soft)" : "var(--danger-soft)",
                  }}
                >
                  <div className="font-semibold flex items-center gap-1.5 text-[var(--ink)]">
                    {result.correct ? (
                      <>
                        <CheckCircle2 className="w-4 h-4 text-[var(--signal)]" /> Correct answer!
                      </>
                    ) : (
                      <>
                        <XCircle className="w-4 h-4 text-[var(--danger)]" /> Incorrect — Correct
                        option: {result.correct_option}
                      </>
                    )}
                  </div>
                  {result.explanation && (
                    <p className="text-[var(--ink-soft)]">{result.explanation}</p>
                  )}
                </div>
              )}

              {explanation && (
                <div className="p-4 bg-[var(--paper)] border border-[var(--line)] text-xs sm:text-sm whitespace-pre-line text-[var(--ink)]">
                  {explanation}
                </div>
              )}
            </div>

            {/* Question Palette */}
            <div className="lg:col-span-4 surface p-5 space-y-3 h-fit">
              <div className="flex items-center justify-between">
                <div className="text-xs font-semibold text-[var(--ink)]">
                  Question Navigator ({questions.length})
                </div>
                <span
                  className="text-[10px] font-semibold uppercase tracking-wider"
                  style={{ color: bank.accent }}
                >
                  {bank.eyebrow}
                </span>
              </div>
              <div className="grid grid-cols-6 gap-1.5 max-h-64 overflow-y-auto">
                {questions.map((_, i) => {
                  const isCurrent = i === idx;
                  return (
                    <button
                      key={i}
                      type="button"
                      onClick={() => {
                        setIdx(i);
                        setChosen(null);
                        setResult(null);
                        setExplanation("");
                      }}
                      className="h-8 text-xs font-medium border cursor-pointer tnum transition-colors"
                      style={
                        isCurrent
                          ? {
                              background: bank.accent,
                              borderColor: bank.accent,
                              color: "#FFFFFF",
                              fontWeight: 600,
                            }
                          : {
                              background: "var(--paper)",
                              borderColor: "var(--line)",
                              color: "var(--ink-soft)",
                            }
                      }
                    >
                      {i + 1}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

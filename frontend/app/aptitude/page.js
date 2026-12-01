"use client";

import { useEffect, useState } from "react";
import { Clock, CheckCircle2, XCircle, Sparkles, ArrowRight } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { apiRequest } from "@/lib/apiRequest";
import { PACKS } from "@/config/packs";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Tabs } from "@/components/ui/Tabs";
import { LoadingSkeleton, EmptyState } from "@/components/ui/Feedback";

const BANKS = [
  { id: "cs_fundamentals", label: "CS Fundamentals (400)", base: "/api/cs/questions", check: "/api/cs/check" },
  { id: "aptitude", label: "Quantitative / Logical / Verbal (300)", base: "/api/aptitude/questions?limit=30", check: "/api/aptitude/check" },
  { id: "school", label: "CBSE Class 9–10 Maths (60)", base: "/api/school/overview", check: "/api/school/check" },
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
    keys = optsRaw.map((o, i) => (typeof o === "object" && o.key ? o.key : ["A", "B", "C", "D"][i] ?? String(i)));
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
  const [bankId, setBankId] = useState("cs_fundamentals");
  const [subject, setSubject] = useState("all");
  const [difficulty, setDifficulty] = useState("all");
  const [questions, setQuestions] = useState([]);
  const [idx, setIdx] = useState(0);
  const [chosen, setChosen] = useState(null);
  const [result, setResult] = useState(null);
  const [explanation, setExplanation] = useState("");
  const [loading, setLoading] = useState(true);
  const [explaining, setExplaining] = useState(false);
  const [timed, setTimed] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [history, setHistory] = useState({ correct: 0, total: 0 });

  const bank = BANKS.find((b) => b.id === bankId) || BANKS[0];

  useEffect(() => {
    let active = true;
    setLoading(true);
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
      .finally(() => active && setLoading(false));

    return () => {
      active = false;
    };
  }, [bankId, subject, difficulty, bank.base]);

  useEffect(() => {
    if (!timed) return;
    const t = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [timed]);

  const q = questions[idx];

  async function submitCheck() {
    if (!q || !chosen) return;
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
    setHistory((h) => ({ correct: h.correct + (isCorrect ? 1 : 0), total: h.total + 1 }));
  }

  async function requestExplain() {
    if (!q) return;
    setExplaining(true);
    try {
      const res = await apiRequest("/api/practice/explain", {
        method: "POST",
        body: { source: bankId, question_id: q.id },
      });
      setExplanation([res?.summary, ...(res?.steps || [])].filter(Boolean).join("\n• ") || "Review step by step.");
    } finally {
      setExplaining(false);
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={
            <div className="flex items-center gap-2">
              <Badge tone="accent">Deterministic Grading</Badge>
              <Badge tone="neutral">Score: {history.correct}/{history.total}</Badge>
            </div>
          }
          title="Aptitude & CS Fundamentals"
          subtitle="Quantitative reasoning, CS core subjects, and CBSE Mathematics backed by server answer keys."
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

        <div className="space-y-3">
          <Tabs activeId={bankId} onChange={setBankId} items={BANKS.map((b) => ({ id: b.id, label: b.label }))} />

          <div className="flex flex-wrap items-center gap-2">
            {bankId === "cs_fundamentals" && (
              <select
                aria-label="CS Subject Filter"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="h-9 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--paper-raised)] px-3 text-xs font-medium text-[var(--ink)]"
              >
                {CS_SUBJECTS.map((s) => (
                  <option key={s.id} value={s.id}>{s.label}</option>
                ))}
              </select>
            )}

            <div className="inline-flex items-center gap-1 p-1 rounded-[var(--radius-md)] bg-[var(--paper-raised)] border border-[var(--line)]">
              {["all", "easy", "medium", "hard"].map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDifficulty(d)}
                  className={`px-2.5 py-1 rounded-[var(--radius-sm)] text-xs capitalize font-medium cursor-pointer ${
                    difficulty === d ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "text-[var(--ink-soft)]"
                  }`}
                >
                  {d}
                </button>
              ))}
            </div>
          </div>
        </div>

        {loading ? (
          <LoadingSkeleton rows={4} />
        ) : !q ? (
          <EmptyState title="No questions matched filters" description="Try resetting the difficulty or subject filter." />
        ) : (
          <div className="grid lg:grid-cols-12 gap-6">
            <div className="lg:col-span-8 surface p-6 space-y-5">
              <div className="flex items-center justify-between text-xs text-[var(--ink-soft)]">
                <span className="font-semibold text-[var(--accent)]">{q.topic}</span>
                <span className="uppercase">{q.difficulty} · Question {idx + 1} of {questions.length}</span>
              </div>

              <h2 className="text-base sm:text-lg font-medium text-[var(--ink)] leading-relaxed">{q.stem}</h2>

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
                      className="tap-target focus-ring w-full text-left px-4 py-3 rounded-[var(--radius-md)] border text-sm transition-colors cursor-pointer"
                      style={{
                        borderColor: result
                          ? isCorrectOpt
                            ? "var(--signal)"
                            : selected
                            ? "var(--danger)"
                            : "var(--line)"
                          : selected
                          ? "var(--accent)"
                          : "var(--line)",
                        background: result
                          ? isCorrectOpt
                            ? "var(--signal-soft)"
                            : selected
                            ? "var(--danger-soft)"
                            : "var(--paper-raised)"
                          : selected
                          ? "var(--accent-soft)"
                          : "var(--paper-raised)",
                      }}
                    >
                      {opt}
                    </button>
                  );
                })}
              </div>

              <div className="flex flex-wrap gap-2.5 pt-2">
                <Button variant="brand" disabled={!chosen || Boolean(result)} onClick={submitCheck}>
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
                  className="p-4 rounded-[var(--radius-md)] text-xs sm:text-sm space-y-1"
                  style={{ background: result.correct ? "var(--signal-soft)" : "var(--danger-soft)" }}
                >
                  <div className="font-semibold flex items-center gap-1.5 text-[var(--ink)]">
                    {result.correct ? (
                      <><CheckCircle2 className="w-4 h-4 text-[var(--signal)]" /> Correct answer!</>
                    ) : (
                      <><XCircle className="w-4 h-4 text-[var(--danger)]" /> Incorrect — Correct option: {result.correct_option}</>
                    )}
                  </div>
                  {result.explanation && <p className="text-[var(--ink-soft)]">{result.explanation}</p>}
                </div>
              )}

              {explanation && (
                <div className="p-4 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] text-xs sm:text-sm whitespace-pre-line text-[var(--ink)]">
                  {explanation}
                </div>
              )}
            </div>

            {/* Question Palette */}
            <div className="lg:col-span-4 surface p-5 space-y-3 h-fit">
              <div className="text-xs font-semibold text-[var(--ink)]">Question Navigator ({questions.length})</div>
              <div className="grid grid-cols-6 gap-1.5 max-h-64 overflow-y-auto">
                {questions.map((_, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => {
                      setIdx(i);
                      setChosen(null);
                      setResult(null);
                      setExplanation("");
                    }}
                    className={`h-8 rounded-[var(--radius-sm)] text-xs font-medium border cursor-pointer ${
                      i === idx
                        ? "bg-[var(--accent)] text-white border-[var(--accent)]"
                        : "bg-[var(--paper)] text-[var(--ink-soft)] border-[var(--line)] hover:border-[var(--accent)]"
                    }`}
                  >
                    {i + 1}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

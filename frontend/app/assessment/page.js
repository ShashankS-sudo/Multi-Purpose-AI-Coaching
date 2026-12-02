"use client";

import { useEffect, useState } from "react";
import { Timer, CheckCircle2, ArrowRight } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { ProgressBar } from "@/components/ui/Progress";
import { ConfirmationDialog, LoadingSkeleton } from "@/components/ui/Feedback";

const CATALOG = [
  { id: "cs_diag", packId: "placement_engineering", title: "CS Fundamentals Mixed Diagnostic", source: "cs_fundamentals", endpoint: "/api/cs/questions?limit=10", check: "/api/cs/check", durationMin: 10 },
  { id: "apt_diag", packId: "placement_engineering", title: "Placement Aptitude Diagnostic", source: "aptitude", endpoint: "/api/aptitude/questions?limit=10", check: "/api/aptitude/check", durationMin: 10 },
  { id: "school_diag", packId: "school_revision", title: "CBSE Class 9–10 Maths Check", source: "school", endpoint: "/api/school/overview", check: "/api/school/check", durationMin: 15 },
];

function normalizeAssessmentOptions(rawOptions) {
  if (Array.isArray(rawOptions)) {
    return rawOptions.map((opt, i) => {
      if (opt && typeof opt === "object") {
        const key = String(opt.key ?? ["A", "B", "C", "D"][i] ?? i);
        const text = String(opt.text ?? opt.label ?? opt.value ?? "");
        return { key, label: text.startsWith(`${key}.`) ? text : `${key}. ${text}` };
      }
      const key = ["A", "B", "C", "D"][i] ?? String(i);
      return { key, label: `${key}. ${String(opt)}` };
    });
  }
  if (rawOptions && typeof rawOptions === "object") {
    return Object.entries(rawOptions).map(([k, v]) => ({ key: k, label: `${k}. ${v}` }));
  }
  return [];
}

export default function AssessmentPage() {
  const { activePack } = useApp();
  const [selectedTest, setSelectedTest] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [idx, setIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [secondsLeft, setSecondsLeft] = useState(600);
  const [loading, setLoading] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [report, setReport] = useState(null);

  useEffect(() => {
    if (!selectedTest || report || loading) return;
    const t = setInterval(() => setSecondsLeft((s) => (s > 0 ? s - 1 : 0)), 1000);
    return () => clearInterval(t);
  }, [selectedTest, report, loading]);

  async function startAssessment(test) {
    setSelectedTest(test);
    setReport(null);
    setAnswers({});
    setIdx(0);
    setSecondsLeft(test.durationMin * 60);
    setLoading(true);
    try {
      const res = await apiRequest(test.endpoint);
      const list = (res?.questions || []).slice(0, 10).map((q) => ({
        id: q.id,
        topic: q.subject || q.chapter || q.node_id || "General",
        stem: q.stem || q.question || "",
        options: normalizeAssessmentOptions(q.options),
      }));
      setQuestions(list);
    } catch {
      setQuestions([]);
    } finally {
      setLoading(false);
    }
  }

  async function gradeAssessment() {
    setLoading(true);
    try {
      let correctCount = 0;
      const checks = await Promise.all(
        questions.map(async (q) => {
          const chosen = answers[q.id];
          if (!chosen) return { id: q.id, topic: q.topic, ok: false };
          const res = await apiRequest(selectedTest.check, {
            method: "POST",
            body: { question_id: q.id, chosen_option: chosen },
          }).catch(() => ({ is_correct: false }));
          const ok = Boolean(res?.is_correct ?? res?.correct);
          if (ok) correctCount += 1;
          return { id: q.id, topic: q.topic, ok };
        })
      );
      const pct = questions.length ? Math.round((correctCount / questions.length) * 100) : 0;
      setReport({ scorePct: pct, correctCount, total: questions.length, checks });
    } finally {
      setLoading(false);
    }
  }

  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const ss = String(secondsLeft % 60).padStart(2, "0");

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={<Badge tone="accent">{activePack.display_name}</Badge>}
          title="Assessments"
          subtitle="Timed server-graded evaluations to calibrate your topic confidence."
          actions={
            selectedTest && !report && (
              <Badge tone="brand" className="font-mono text-sm">
                <Timer className="w-3.5 h-3.5" /> {mm}:{ss}
              </Badge>
            )
          }
        />

        {!selectedTest ? (
          CATALOG.filter((c) => c.packId === activePack.pack_id).length === 0 ? (
            <div className="surface p-6 max-w-2xl space-y-3">
              <div className="text-sm font-semibold text-[var(--ink)]">
                {activePack.display_name} Proficiency &amp; Practice Checks
              </div>
              <p className="text-xs text-[var(--ink-soft)] leading-relaxed">
                Timed CS/Maths diagnostics belong to Placement Engineering and School Revision. For Adult English evaluations, use Guided Practice &amp; Regional Bridge.
              </p>
            </div>
          ) : (
            <div className="grid md:grid-cols-3 gap-5">
              {CATALOG.filter((c) => c.packId === activePack.pack_id).map((c) => (
                <div key={c.id} className="surface p-5 flex flex-col justify-between gap-4">
                  <div>
                    <Badge tone="neutral">{c.durationMin} mins · 10 Questions</Badge>
                    <h2 className="font-display text-lg font-bold text-[var(--ink)] mt-3">{c.title}</h2>
                    <p className="text-xs text-[var(--ink-soft)] mt-1.5">
                      Server-verified deterministic scoring with per-topic mastery summary upon completion.
                    </p>
                  </div>
                  <Button variant="brand" size="sm" onClick={() => startAssessment(c)}>
                    Begin Assessment <ArrowRight className="w-3.5 h-3.5" />
                  </Button>
                </div>
              ))}
            </div>
          )
        ) : loading ? (
          <LoadingSkeleton rows={4} />
        ) : report ? (
          <div className="surface p-6 sm:p-8 space-y-5 max-w-2xl">
            <Badge tone="success" showIcon>Assessment Complete</Badge>
            <h2 className="font-display text-3xl font-bold text-[var(--ink)]">
              Score: {report.scorePct}% ({report.correctCount}/{report.total})
            </h2>
            <ProgressBar value={report.scorePct} label="Overall Accuracy" color="var(--signal)" />
            <div className="grid sm:grid-cols-2 gap-2 pt-2">
              {report.checks.map((c, i) => (
                <div
                  key={c.id}
                  className="p-2.5 rounded-[var(--radius-sm)] border border-[var(--line)] text-xs flex justify-between"
                >
                  <span>Q{i + 1} · {c.topic}</span>
                  <span style={{ color: c.ok ? "var(--signal)" : "var(--danger)" }}>
                    {c.ok ? "Pass" : "Review"}
                  </span>
                </div>
              ))}
            </div>
            <Button variant="secondary" onClick={() => setSelectedTest(null)}>Back to Assessments</Button>
          </div>
        ) : questions[idx] ? (
          <div className="grid lg:grid-cols-12 gap-6">
            <div className="lg:col-span-8 surface p-6 space-y-5">
              <div className="flex justify-between text-xs text-[var(--ink-soft)]">
                <span className="font-semibold text-[var(--accent)]">{questions[idx].topic}</span>
                <span>Question {idx + 1} of {questions.length}</span>
              </div>
              <h2 className="text-base sm:text-lg font-medium text-[var(--ink)]">{questions[idx].stem}</h2>
              <div className="space-y-2.5">
                {questions[idx].options.map((opt) => {
                  const active = answers[questions[idx].id] === opt.key;
                  return (
                    <button
                      key={opt.key}
                      type="button"
                      onClick={() => setAnswers({ ...answers, [questions[idx].id]: opt.key })}
                      className={`w-full text-left px-4 py-3 rounded-[var(--radius-md)] border text-sm cursor-pointer ${
                        active
                          ? "bg-[var(--accent-soft)] border-[var(--accent)] text-[var(--ink)]"
                          : "bg-[var(--paper-raised)] border-[var(--line)] text-[var(--ink)]"
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
              <div className="flex flex-wrap justify-between gap-2 pt-2">
                <div className="flex gap-2">
                  <Button size="sm" variant="secondary" disabled={idx === 0} onClick={() => setIdx((i) => i - 1)}>
                    Previous
                  </Button>
                  <Button size="sm" variant="secondary" disabled={idx === questions.length - 1} onClick={() => setIdx((i) => i + 1)}>
                    Next
                  </Button>
                </div>
                <Button size="sm" variant="brand" onClick={() => setConfirmOpen(true)}>
                  <CheckCircle2 className="w-3.5 h-3.5" /> Submit Assessment
                </Button>
              </div>
            </div>

            <div className="lg:col-span-4 surface p-5 space-y-3 h-fit">
              <div className="text-xs font-semibold text-[var(--ink)]">
                Answered {Object.keys(answers).length}/{questions.length}
              </div>
              <div className="grid grid-cols-5 gap-1.5">
                {questions.map((q, i) => (
                  <button
                    key={q.id}
                    type="button"
                    onClick={() => setIdx(i)}
                    className={`h-8 rounded-[var(--radius-sm)] text-xs font-medium border cursor-pointer ${
                      i === idx
                        ? "bg-[var(--accent)] text-white border-[var(--accent)]"
                        : answers[q.id]
                        ? "bg-[var(--signal-soft)] text-[var(--signal)] border-[var(--signal)]/40"
                        : "bg-[var(--paper)] text-[var(--ink-soft)] border-[var(--line)]"
                    }`}
                  >
                    {i + 1}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : null}

        <ConfirmationDialog
          open={confirmOpen}
          onClose={() => setConfirmOpen(false)}
          onConfirm={gradeAssessment}
          title="Submit assessment now?"
          message={`You have answered ${Object.keys(answers).length} of ${questions.length} questions.`}
          confirmLabel="Grade Submission"
        />
      </div>
    </AppShell>
  );
}

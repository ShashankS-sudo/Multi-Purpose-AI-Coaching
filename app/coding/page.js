"use client";

import { useEffect, useState } from "react";
import { Play, Send, Lightbulb, Terminal, Clock, ShieldCheck } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { apiRequest } from "@/lib/apiRequest";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { LoadingSkeleton } from "@/components/ui/Feedback";

const LANGS = [
  { key: "python", label: "Python 3" },
  { key: "java", label: "Java" },
  { key: "cpp", label: "C++ 20" },
  { key: "c", label: "C" },
];

export default function CodingPage() {
  const [problems, setProblems] = useState([]);
  const [problem, setProblem] = useState(null);
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState("");
  const [running, setRunning] = useState(false);
  const [runResult, setRunResult] = useState(null);
  const [hintLevel, setHintLevel] = useState(0);
  const [hintText, setHintText] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest("/api/coding/problems")
      .then((res) => {
        const list = res?.problems || [];
        setProblems(list);
        if (list[0]) {
          setProblem(list[0]);
          setCode(list[0].starter_code?.python || "");
        }
      })
      .finally(() => setLoading(false));
  }, []);

  function selectProblem(id) {
    const found = problems.find((p) => p.id === id);
    if (!found) return;
    setProblem(found);
    setCode(found.starter_code?.[language] || "");
    setRunResult(null);
    setHintLevel(0);
    setHintText("");
  }

  function switchLang(next) {
    setLanguage(next);
    if (problem?.starter_code?.[next]) {
      setCode(problem.starter_code[next]);
    }
    setRunResult(null);
  }

  async function execute(runType) {
    if (!problem || running) return;
    setRunning(true);
    try {
      const res = await apiRequest("/api/coding/run", {
        method: "POST",
        allowMock: false,
        body: { problem_id: problem.id, language, code, run_type: runType },
      });
      setRunResult({
        status: res.status || "Executed",
        passed: res.tests_passed ?? 0,
        total: res.tests_total ?? 0,
        runtime_ms: res.runtime_ms ?? res.max_runtime_ms ?? 0,
        memory_kb: res.max_memory_kb ?? 0,
        results: res.results || [],
      });
    } catch (err) {
      setRunResult({
        status: "Sandbox Error",
        passed: 0,
        total: problem.sample_tests?.length || 0,
        runtime_ms: 0,
        memory_kb: 0,
        results: [],
        error: err?.message || "Execution failed.",
      });
    } finally {
      setRunning(false);
    }
  }

  async function requestHint() {
    if (!problem || hintLevel >= 3) return;
    const next = hintLevel + 1;
    try {
      const res = await apiRequest("/api/coding/hint", {
        method: "POST",
        allowMock: false,
        body: { problem_id: problem.id, language, user_code: code, hint_level: next, message: "" },
      });
      setHintLevel(next);
      setHintText(res?.hint_text || res?.hint || "Check boundary conditions and time complexity.");
    } catch (err) {
      setHintLevel(next);
      setHintText(
        err?.status === 401
          ? "Sign in to unlock tracked Socratic coding hints from the AI gateway."
          : "Identify the repeated inner lookup and replace it with O(1) hashing or two pointers."
      );
    }
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <PageHeader
          badge={
            <Badge tone="success" showIcon>
              Isolated Backend Sandbox · 60 Problems
            </Badge>
          }
          title="Coding Workspace"
          subtitle="Write Python, Java, C++, or C and verify against sample and hidden test cases."
          actions={
            problem && (
              <select
                aria-label="Select Problem"
                value={problem.id}
                onChange={(e) => selectProblem(e.target.value)}
                className="h-9 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--paper-raised)] px-3 text-xs font-semibold text-[var(--ink)] max-w-xs"
              >
                {problems.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title} ({p.difficulty})
                  </option>
                ))}
              </select>
            )
          }
        />

        {loading || !problem ? (
          <LoadingSkeleton rows={5} />
        ) : (
          <div className="grid lg:grid-cols-12 gap-5 items-start">
            {/* Left Problem Description & Hints */}
            <div className="lg:col-span-5 surface p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="font-display text-lg font-bold text-[var(--ink)]">{problem.title}</h2>
                <Badge tone={problem.difficulty === "hard" ? "danger" : problem.difficulty === "easy" ? "success" : "accent"}>
                  {problem.difficulty}
                </Badge>
              </div>

              <p className="text-sm text-[var(--ink-soft)] leading-relaxed">{problem.statement}</p>

              {problem.constraints && (
                <div className="p-3 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] text-xs font-mono text-[var(--ink)]">
                  Constraints: {problem.constraints}
                </div>
              )}

              <div className="space-y-2">
                <div className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                  Sample Test Cases
                </div>
                {(problem.sample_tests || []).map((t, i) => (
                  <div key={i} className="p-3 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] font-mono text-xs space-y-1">
                    <div className="text-[var(--ink)]">Input: {t.input}</div>
                    <div className="text-[var(--signal)]">Expected: {t.expected_output}</div>
                  </div>
                ))}
              </div>

              <div className="p-4 rounded-[var(--radius-md)] bg-[var(--accent-soft)] space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[var(--ink)] inline-flex items-center gap-1.5">
                    <Lightbulb className="w-3.5 h-3.5 text-[var(--accent)]" /> Socratic Hints ({hintLevel}/3)
                  </span>
                  <Button size="sm" variant="secondary" disabled={hintLevel >= 3} onClick={requestHint}>
                    {hintLevel >= 3 ? "Max Unlocked" : `Unlock Hint ${hintLevel + 1}`}
                  </Button>
                </div>
                {hintText && <p className="text-xs text-[var(--ink)] leading-relaxed">{hintText}</p>}
              </div>
            </div>

            {/* Right Editor + Output Console */}
            <div className="lg:col-span-7 space-y-4">
              <div className="surface overflow-hidden">
                <div className="px-4 py-2.5 border-b border-[var(--line)] bg-[var(--paper)] flex flex-wrap items-center justify-between gap-2">
                  <select
                    aria-label="Compiler Language"
                    value={language}
                    onChange={(e) => switchLang(e.target.value)}
                    className="h-8 rounded-[var(--radius-sm)] border border-[var(--line)] bg-white px-2.5 text-xs font-semibold text-[var(--ink)]"
                  >
                    {LANGS.map((l) => (
                      <option key={l.key} value={l.key}>{l.label}</option>
                    ))}
                  </select>

                  <span className="text-[11px] text-[var(--ink-soft)] inline-flex items-center gap-1">
                    <ShieldCheck className="w-3.5 h-3.5 text-[var(--signal)]" /> Never executed in browser
                  </span>
                </div>

                <textarea
                  aria-label="Code editor"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  rows={15}
                  spellCheck={false}
                  className="w-full bg-[#15283A] text-[#D8E3EB] font-mono text-xs sm:text-sm p-4 focus:outline-none leading-relaxed"
                />

                <div className="px-4 py-3 border-t border-[var(--line)] flex flex-wrap items-center justify-between gap-2 bg-[var(--paper-raised)]">
                  <div className="text-xs text-[var(--ink-soft)] inline-flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5" /> Time Limit: 1000ms
                  </div>
                  <div className="flex gap-2">
                    <Button size="sm" variant="secondary" loading={running} onClick={() => execute("sample")}>
                      <Play className="w-3.5 h-3.5" /> Run Sample
                    </Button>
                    <Button size="sm" variant="brand" loading={running} onClick={() => execute("submit")}>
                      <Send className="w-3.5 h-3.5" /> Submit Solution
                    </Button>
                  </div>
                </div>
              </div>

              {runResult && (
                <div className="surface p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="inline-flex items-center gap-2 text-sm font-semibold">
                      <Terminal className="w-4 h-4 text-[var(--ink-soft)]" />
                      <span style={{ color: runResult.status === "Accepted" ? "var(--signal)" : "var(--danger)" }}>
                        {runResult.status}
                      </span>
                    </div>
                    <div className="text-xs font-mono text-[var(--ink-soft)]">
                      Passed {runResult.passed}/{runResult.total} · {runResult.runtime_ms}ms
                    </div>
                  </div>

                  {runResult.error && (
                    <pre className="p-3 rounded-[var(--radius-sm)] bg-[var(--danger-soft)] text-xs font-mono text-[var(--danger)] whitespace-pre-wrap">
                      {runResult.error}
                    </pre>
                  )}

                  {runResult.results.length > 0 && (
                    <div className="space-y-2">
                      {runResult.results.map((r, i) => (
                        <div
                          key={r.test_id || i}
                          className="p-2.5 rounded-[var(--radius-sm)] bg-[var(--paper)] border border-[var(--line)] text-xs font-mono space-y-1"
                        >
                          <div className="flex justify-between">
                            <span>Case {i + 1} ({r.kind})</span>
                            <span style={{ color: r.passed ? "var(--signal)" : "var(--danger)" }}>
                              {r.status}
                            </span>
                          </div>
                          {r.actual_output !== undefined && (
                            <div className="text-[var(--ink-soft)]">Output: {r.actual_output || "(empty)"}</div>
                          )}
                          {r.stderr && <div className="text-[var(--danger)]">Stderr: {r.stderr}</div>}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

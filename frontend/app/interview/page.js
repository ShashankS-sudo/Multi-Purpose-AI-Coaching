"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { MessagesSquare, Send, BookOpen, Lock, ChevronLeft, ChevronRight, Bot } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import PackBoundaryCard from "@/components/access/PackBoundaryCard";
import { useApp } from "@/components/layout/AppProvider";
import { isRouteSupportedForPack } from "@/config/packs";
import { apiRequest } from "@/lib/apiRequest";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Tabs } from "@/components/ui/Tabs";
import { LoadingSkeleton } from "@/components/ui/Feedback";
import TutorChatbot from "@/components/tutor/TutorChatbot";

const HR_PROMPTS = [
  { id: "hr1", subject: "Ownership", question_text: "Tell me about a time a production bug or deadline slipped. How did you handle communication and recovery?", key_points: ["Own accountability without blaming", "Describe concrete root cause", "Share preventive measure"] },
  { id: "hr2", subject: "Collaboration", question_text: "Describe a technical disagreement with a teammate and how you reached an engineering decision.", key_points: ["Focus on trade-offs & data", "Listen before proposing", "Document outcome"] },
  { id: "hr3", subject: "Growth", question_text: "Which CS concept took you longest to master, and what approach unlocked it?", key_points: ["Honest self-reflection", "Structured practice method", "Practical application"] },
];

export default function InterviewPage() {
  const { activePack, isAuthenticated, notify } = useApp();
  const routeSupported = isRouteSupportedForPack(activePack.pack_id, "/interview");
  const [tab, setTab] = useState("tutor");
  const [subjects, setSubjects] = useState([]);
  const [bank, setBank] = useState([]);
  const [tutorSubjectFilter, setTutorSubjectFilter] = useState("ALL");
  const [selectedQuestionId, setSelectedQuestionId] = useState("");
  const [selectedSubject, setSelectedSubject] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [completed, setCompleted] = useState(false);
  const [messages, setMessages] = useState([]);
  const [rubric, setRubric] = useState(null);
  const [score05, setScore05] = useState(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  // HR self-check state
  const [hrAnswer, setHrAnswer] = useState({});

  useEffect(() => {
    if (!routeSupported) {
      setSubjects([]);
      setBank([]);
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    apiRequest("/api/interview/questions")
      .then((res) => {
        if (!active) return;
        const subs = res?.subjects || [];
        const qs = res?.questions || [];
        setSubjects(subs);
        setSelectedSubject(subs[0] || "OOP");
        setBank(qs);
        if (qs[0]?.id) setSelectedQuestionId(qs[0].id);
      })
      .catch(() => {
        if (!active) return;
        setSubjects([]);
        setBank([]);
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [routeSupported, activePack.pack_id]);

  const filteredQuestions =
    tutorSubjectFilter === "ALL"
      ? bank
      : bank.filter((q) => q.subject === tutorSubjectFilter);

  const selectedQuestion =
    filteredQuestions.find((q) => q.id === selectedQuestionId) ||
    filteredQuestions[0] ||
    null;

  const selectedIdx = selectedQuestion
    ? filteredQuestions.findIndex((q) => q.id === selectedQuestion.id)
    : -1;

  function selectSubjectFilter(nextSub) {
    setTutorSubjectFilter(nextSub);
    const nextList = nextSub === "ALL" ? bank : bank.filter((q) => q.subject === nextSub);
    if (nextList.length > 0 && !nextList.some((q) => q.id === selectedQuestionId)) {
      setSelectedQuestionId(nextList[0].id);
    }
  }

  function stepQuestion(delta) {
    if (filteredQuestions.length === 0 || selectedIdx < 0) return;
    const nextIdx = (selectedIdx + delta + filteredQuestions.length) % filteredQuestions.length;
    setSelectedQuestionId(filteredQuestions[nextIdx].id);
  }

  async function startSession() {
    setSending(true);
    try {
      const res = await apiRequest("/api/interview/session/start", {
        method: "POST",
        allowMock: false,
        body: { subject: selectedSubject || "OOP" },
      });
      setSessionId(res.session_id);
      setCompleted(false);
      setRubric(null);
      setScore05(null);
      const qText =
        typeof res.current_question === "string"
          ? res.current_question
          : res.current_question?.question_text;
      setMessages([
        { role: "ai", text: qText || `Let's begin your ${selectedSubject} technical interview.` },
      ]);
    } catch (err) {
      if (err?.status === 401 || err?.status === 403) {
        notify("Sign in with OTP to start a tracked mock interview session.", "error");
      } else {
        notify(err?.message || "Could not start interview session.", "error");
      }
    } finally {
      setSending(false);
    }
  }

  async function sendAnswer(e) {
    e.preventDefault();
    if (!input.trim() || !sessionId || sending) return;
    const text = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "learner", text }]);
    setSending(true);
    try {
      const res = await apiRequest(`/api/interview/session/${sessionId}/answer`, {
        method: "POST",
        allowMock: false,
        body: { learner_text: text },
      });
      const ev = res?.evaluation || {};
      const bd = ev.breakdown || res?.rubric_scores;
      if (bd) setRubric(bd);
      if (ev.score_0_5 !== undefined) setScore05(ev.score_0_5);
      const nextQ =
        typeof res?.next_question === "string"
          ? res.next_question
          : res?.next_question?.question_text;
      const reply = [
        ev.feedback || res?.ai_feedback,
        ev.suggested_improvement ? `Tip: ${ev.suggested_improvement}` : "",
        nextQ ? `Next: ${nextQ}` : "",
        res?.session_report?.summary ? `Session Summary: ${res.session_report.summary}` : "",
      ]
        .filter(Boolean)
        .join("\n\n");
      if (res?.state === "completed") setCompleted(true);
      setMessages((m) => [...m, { role: "ai", text: reply || "Good explanation. Let's continue." }]);
    } catch (err) {
      setMessages((m) => [...m, { role: "ai", text: err?.message || "Temporary issue submitting turn." }]);
    } finally {
      setSending(false);
    }
  }

  if (!routeSupported) {
    return (
      <AppShell>
        <PackBoundaryCard
          routePath="/interview"
          moduleTitle="Interview Studio"
          description="Technical mock interviews and software engineering rubric scoring belong to Placement Engineering."
        />
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={<Badge tone="accent">Technical &amp; HR Preparation</Badge>}
          title="Interview Studio"
          subtitle="Practise multi-turn technical interviews scored 0–5 on correctness, clarity, and depth, plus HR scenarios."
          actions={
            <Tabs
              activeId={tab}
              onChange={setTab}
              items={[
                { id: "tutor", label: "AI Interview Tutor" },
                { id: "technical", label: "Technical Mock" },
                { id: "hr", label: "HR Practice" },
                { id: "bank", label: `Question Bank (${bank.length})` },
              ]}
            />
          }
        />

        {loading ? (
          <LoadingSkeleton rows={4} />
        ) : tab === "tutor" ? (
          <div className="grid lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-4 surface p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)] tnum">
                  DB Questions ({filteredQuestions.length})
                </span>
                <div className="flex items-center gap-1">
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={filteredQuestions.length <= 1}
                    onClick={() => stepQuestion(-1)}
                    aria-label="Previous question"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" />
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={filteredQuestions.length <= 1}
                    onClick={() => stepQuestion(1)}
                    aria-label="Next question"
                  >
                    <ChevronRight className="w-3.5 h-3.5" />
                  </Button>
                </div>
              </div>

              <select
                aria-label="Filter interview questions by subject"
                value={tutorSubjectFilter}
                onChange={(e) => selectSubjectFilter(e.target.value)}
                className="w-full h-9 rounded-none border border-[var(--line)] bg-[var(--paper-raised)] px-3 text-xs font-medium text-[var(--ink)] focus:outline-none focus:border-[var(--ink)]"
              >
                <option value="ALL">All Subjects ({bank.length})</option>
                {subjects.map((sub) => (
                  <option key={sub} value={sub}>
                    {sub}
                  </option>
                ))}
              </select>

              <div className="space-y-1.5 max-h-[420px] overflow-y-auto pr-1">
                {filteredQuestions.map((q) => {
                  const active = selectedQuestion?.id === q.id;
                  return (
                    <button
                      key={q.id}
                      type="button"
                      onClick={() => setSelectedQuestionId(q.id)}
                      className={`w-full text-left p-2.5 rounded-none border text-xs transition-colors cursor-pointer space-y-1 ${
                        active
                          ? "bg-[var(--accent-soft)] border-[var(--ink)] text-[var(--ink)]"
                          : "bg-[var(--paper)] border-[var(--line)] text-[var(--ink-soft)] hover:text-[var(--ink)]"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[var(--accent)]">{q.subject}</span>
                        <span className="uppercase text-[10px] tnum">{q.difficulty}</span>
                      </div>
                      <p className="line-clamp-2 leading-snug">{q.question_text}</p>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="lg:col-span-8 space-y-4">
              {selectedQuestion ? (
                <>
                  <div className="surface-strong p-4 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Badge tone="accent">{selectedQuestion.subject}</Badge>
                        <Badge
                          tone={
                            selectedQuestion.difficulty === "hard"
                              ? "danger"
                              : selectedQuestion.difficulty === "easy"
                              ? "success"
                              : "neutral"
                          }
                        >
                          {selectedQuestion.difficulty}
                        </Badge>
                      </div>
                      <span className="text-xs text-[var(--ink-soft)] tnum">
                        Question {selectedIdx + 1} of {filteredQuestions.length}
                      </span>
                    </div>
                    <h2 className="font-display text-base sm:text-lg font-semibold text-[var(--ink)] leading-snug">
                      {selectedQuestion.question_text}
                    </h2>
                  </div>

                  <TutorChatbot
                    mode="interview"
                    itemId={selectedQuestion.id}
                    itemTitle={`${selectedQuestion.subject} (${selectedQuestion.difficulty})`}
                    itemSubtitle={selectedQuestion.question_text}
                  />
                </>
              ) : (
                <div className="surface p-6 text-sm text-[var(--ink-soft)]">
                  No interview questions available in this filter.
                </div>
              )}
            </div>
          </div>
        ) : tab === "technical" ? (
          <div className="grid lg:grid-cols-12 gap-6">
            <div className="lg:col-span-4 surface p-5 space-y-4">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                Select Subject ({subjects.length})
              </div>
              <div className="space-y-1.5">
                {subjects.map((sub) => (
                  <button
                    key={sub}
                    type="button"
                    onClick={() => {
                      setSelectedSubject(sub);
                      setSessionId(null);
                      setCompleted(false);
                      setMessages([]);
                    }}
                    className={`w-full text-left px-3 py-2 rounded-none border text-xs font-medium cursor-pointer ${
                      selectedSubject === sub
                        ? "bg-[var(--accent-soft)] border-[var(--ink)] text-[var(--ink)]"
                        : "bg-[var(--paper)] border-[var(--line)] text-[var(--ink-soft)]"
                    }`}
                  >
                    {sub}
                  </button>
                ))}
              </div>

              {!isAuthenticated && (
                <div className="p-3 rounded-none bg-[var(--paper)] border border-[var(--line)] text-xs text-[var(--ink-soft)] space-y-2">
                  <div className="font-medium text-[var(--ink)] inline-flex items-center gap-1">
                    <Lock className="w-3.5 h-3.5" /> Auth Required for Live Sessions
                  </div>
                  <p>Sign in to save your interview sessions and rubric scores to your profile.</p>
                  <Link href="/login"><Button size="sm" variant="secondary">Sign in</Button></Link>
                </div>
              )}

              <Button variant="brand" loading={sending} onClick={startSession} className="w-full">
                <MessagesSquare className="w-4 h-4" /> Start {selectedSubject} Session
              </Button>
            </div>

            <div className="lg:col-span-8 surface p-5 flex flex-col h-[540px]">
              <div className="pb-3 border-b border-[var(--line)] flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-semibold text-[var(--ink)]">
                  {sessionId ? `${selectedSubject} Interview Session` : "Ready to start"}
                </span>
                {(rubric || score05 !== null) && (
                  <div className="flex flex-wrap gap-1.5">
                    {score05 !== null && <Badge tone="success" className="tnum">Score: {score05}/5</Badge>}
                    {rubric && Object.entries(rubric).map(([k, v]) => (
                      <Badge key={k} tone="accent" className="tnum">{k}: {v}{Number(v) > 5 ? "/100" : "/5"}</Badge>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex-1 overflow-y-auto py-4 space-y-3">
                {messages.length === 0 ? (
                  <p className="text-sm text-[var(--ink-soft)]">
                    Pick a subject on the left and click &ldquo;Start Session&rdquo; to begin a multi-turn interview.
                  </p>
                ) : (
                  messages.map((m, i) => (
                    <div
                      key={i}
                      className={`p-3.5 rounded-none text-sm whitespace-pre-line max-w-[85%] ${
                        m.role === "learner"
                          ? "ml-auto bg-[var(--ink)] text-white"
                          : "bg-[var(--paper)] border border-[var(--line)] text-[var(--ink)]"
                      }`}
                    >
                      {m.text}
                    </div>
                  ))
                )}
              </div>

              <form onSubmit={sendAnswer} className="pt-3 border-t border-[var(--line)] flex gap-2">
                <input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  disabled={!sessionId || completed || sending}
                  placeholder={completed ? "Interview session completed — start a new session" : sessionId ? "Write your structured explanation..." : "Start a session first"}
                  className="flex-1 h-10 rounded-none border border-[var(--line)] px-3 text-sm bg-[var(--paper-raised)] focus:outline-none focus:border-[var(--ink)]"
                />
                <Button type="submit" variant="brand" disabled={!sessionId || completed || !input.trim()} loading={sending}>
                  <Send className="w-4 h-4" /> Send
                </Button>
              </form>
            </div>
          </div>
        ) : tab === "hr" ? (
          <div className="space-y-4">
            {HR_PROMPTS.map((hr) => (
              <div key={hr.id} className="surface p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <Badge tone="accent">{hr.subject}</Badge>
                  <span className="text-xs text-[var(--ink-soft)]">STAR Framework Drill</span>
                </div>
                <h2 className="text-sm font-semibold text-[var(--ink)]">{hr.question_text}</h2>
                <textarea
                  rows={3}
                  value={hrAnswer[hr.id] || ""}
                  onChange={(e) => setHrAnswer({ ...hrAnswer, [hr.id]: e.target.value })}
                  placeholder="Draft Situation, Task, Action, and Result..."
                  className="w-full rounded-none border border-[var(--line)] p-3 text-xs bg-[var(--paper)]"
                />
                <div className="text-xs text-[var(--ink-soft)]">
                  Checklist: {hr.key_points.join(" · ")}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="grid md:grid-cols-2 gap-4">
            {bank.map((q) => (
              <div key={q.id} className="surface p-4 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <Badge tone="neutral">{q.subject}</Badge>
                  <span className="uppercase text-[var(--ink-soft)] tnum">{q.difficulty}</span>
                </div>
                <div className="text-sm font-medium text-[var(--ink)] inline-flex items-start gap-2">
                  <BookOpen className="w-4 h-4 text-[var(--accent)] shrink-0 mt-0.5" />
                  <span>{q.question_text}</span>
                </div>
                <div className="pt-1">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => {
                      setTutorSubjectFilter("ALL");
                      setSelectedQuestionId(q.id);
                      setTab("tutor");
                    }}
                  >
                    <Bot className="w-3.5 h-3.5" /> Discuss with AI Tutor
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}

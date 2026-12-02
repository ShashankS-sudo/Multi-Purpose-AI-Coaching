"use client";

import { useEffect, useState } from "react";
import { Sparkles, Send, RotateCcw, Shield, BookOpen, History, Cpu } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { normalizeCoachResponse } from "@/lib/coachNormalize";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

const DEFAULT_PROMPTS_BY_PACK = {
  placement_engineering: [
    "Explain binary search step by step with time complexity.",
    "Compare virtual memory paging vs segmentation concisely.",
    "Compare B-Tree and Hash indexes in DBMS.",
  ],
  school_revision: [
    "Solve x^2 - 5x + 6 = 0 step by step for Class 10.",
    "Explain the basic proportionality theorem (Triangles).",
    "Derive sin^2(theta) + cos^2(theta) = 1.",
  ],
  adult_english: [
    "How do I politely ask my manager for leave tomorrow?",
    "Teach me to introduce myself clearly at a job interview.",
    "Help me phrase a polite bank enquiry.",
  ],
};

function makeInitialMessage(pack) {
  return {
    role: "assistant",
    status: "answered",
    answer: `${pack.display_name} AI Coach ready. Ask a specific question or select a prompt tailored to ${pack.display_name}.`,
    explanation: `Active context: ${pack.display_name} (${pack.safety_profile}). Conversations stay isolated to this package.`,
    steps: [],
    sources: [],
    meta: { grounded: false, evidence_level: "session_init" },
  };
}

function StatusTag({ status, evidenceLevel }) {
  if (status === "blocked") {
    return (
      <span className="inline-block text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 bg-[var(--danger-soft)] text-[var(--danger)] border border-[var(--danger)]/30">
        Guardrail Blocked
      </span>
    );
  }
  if (status === "redirected") {
    return (
      <span className="inline-block text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 bg-[var(--accent-soft)] text-[var(--accent)] border border-[var(--accent)]/30">
        Scope Redirect
      </span>
    );
  }
  if (status === "insufficient_evidence") {
    return (
      <span className="inline-block text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 bg-[var(--paper)] text-[var(--ink-soft)] border border-[var(--line)]">
        Missing Curriculum Evidence
      </span>
    );
  }
  if (status === "clarification_needed") {
    return (
      <span className="inline-block text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 bg-[var(--accent-soft)] text-[var(--accent)] border border-[var(--accent)]/30">
        Clarification Needed
      </span>
    );
  }
  if (evidenceLevel === "verified_material") {
    return (
      <span className="inline-block text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 bg-[var(--signal-soft)] text-[var(--signal)] border border-[var(--signal)]/30">
        Verified Material
      </span>
    );
  }
  if (evidenceLevel === "general_concept") {
    return (
      <span className="inline-block text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 bg-[var(--paper-raised)] text-[var(--ink-soft)] border border-[var(--line)]">
        General Explanation
      </span>
    );
  }
  return null;
}

export default function CoachPage() {
  const { activePack, isAuthenticated, notify } = useApp();
  const packId = activePack.pack_id;

  // Keep each package's active session & message list completely isolated.
  const [threadsByPack, setThreadsByPack] = useState({});
  const [contextData, setContextData] = useState(null);
  const [tutorHealth, setTutorHealth] = useState(null);
  const [selectedModule, setSelectedModule] = useState("coach");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const activeThread = threadsByPack[packId] || {
    sessionId: null,
    messages: [makeInitialMessage(activePack)],
  };

  useEffect(() => {
    let active = true;
    apiRequest("/api/tutor/health", { skipCache: true })
      .then((res) => active && setTutorHealth(res))
      .catch(() => active && setTutorHealth(null));
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!isAuthenticated) return;
    let active = true;
    setSelectedModule("coach");
    apiRequest(`/api/coach/context?pack_id=${encodeURIComponent(packId)}`, { skipCache: true })
      .then((res) => {
        if (!active) return;
        setContextData(res);
      })
      .catch(() => {
        if (!active) return;
        setContextData(null);
      });
    return () => {
      active = false;
    };
  }, [packId, isAuthenticated]);

  const suggestions =
    contextData?.pack_id === packId && Array.isArray(contextData?.suggested_prompts)
      ? contextData.suggested_prompts
      : DEFAULT_PROMPTS_BY_PACK[packId] || DEFAULT_PROMPTS_BY_PACK.placement_engineering;

  const allowedModules =
    contextData?.pack_id === packId && Array.isArray(contextData?.allowed_modules)
      ? contextData.allowed_modules
      : ["coach"];

  const recentSessions =
    contextData?.pack_id === packId && Array.isArray(contextData?.recent_sessions)
      ? contextData.recent_sessions
      : [];

  async function resumeSavedSession(sid) {
    if (!sid || loading) return;
    setLoading(true);
    try {
      const res = await apiRequest(
        `/api/coach/session/${encodeURIComponent(sid)}?pack_id=${encodeURIComponent(packId)}`,
        { skipCache: true }
      );
      const loaded = Array.isArray(res?.messages)
        ? res.messages.map((m) =>
            m.role === "user"
              ? { role: "user", answer: typeof m.text === "string" ? m.text : "" }
              : { role: "assistant", ...normalizeCoachResponse(m, packId) }
          )
        : [makeInitialMessage(activePack)];
      setThreadsByPack((prev) => ({
        ...prev,
        [packId]: {
          sessionId: res?.session_id || sid,
          messages: loaded.length > 0 ? loaded : [makeInitialMessage(activePack)],
        },
      }));
    } catch (err) {
      notify(err?.message || "Unable to load that session.", "error");
    } finally {
      setLoading(false);
    }
  }

  async function sendMessage(textToSend) {
    const prompt = (textToSend ?? input).trim();
    if (!prompt || loading) return;
    if (!textToSend) setInput("");

    const currentThread = threadsByPack[packId] || {
      sessionId: null,
      messages: [makeInitialMessage(activePack)],
    };
    let sid = currentThread.sessionId;

    setThreadsByPack((prev) => ({
      ...prev,
      [packId]: {
        sessionId: sid,
        messages: [...(prev[packId]?.messages || currentThread.messages), { role: "user", answer: prompt }],
      },
    }));
    setLoading(true);

    try {
      if (!sid) {
        const started = await apiRequest("/api/coach/session/start", {
          method: "POST",
          body: { pack_id: packId, module: selectedModule },
        });
        sid = started?.session_id;
      }

      const rawResp = await apiRequest(`/api/coach/session/${encodeURIComponent(sid)}/message`, {
        method: "POST",
        body: {
          pack_id: packId,
          module: selectedModule,
          message: prompt,
        },
      });
      const normalized = normalizeCoachResponse(rawResp, packId);

      setThreadsByPack((prev) => ({
        ...prev,
        [packId]: {
          sessionId: normalized.session_id || sid,
          messages: [
            ...(prev[packId]?.messages || []),
            { role: "assistant", ...normalized },
          ],
        },
      }));
    } catch (err) {
      const safeErr =
        err?.status === 401
          ? "Please sign in with OTP to run authenticated coaching turns."
          : typeof err?.message === "string" && err.message && !err.message.includes("[object Object]")
          ? err.message
          : "Coach gateway temporarily unavailable.";
      notify(safeErr, "error");
      setThreadsByPack((prev) => ({
        ...prev,
        [packId]: {
          sessionId: sid,
          messages: [
            ...(prev[packId]?.messages || []),
            {
              role: "assistant",
              status: "error",
              answer: safeErr,
              explanation: "",
              steps: [],
              sources: [],
              meta: {},
            },
          ],
        },
      }));
    } finally {
      setLoading(false);
    }
  }

  function resetChat() {
    setThreadsByPack((prev) => ({
      ...prev,
      [packId]: {
        sessionId: null,
        messages: [makeInitialMessage(activePack)],
      },
    }));
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <PageHeader
          badge={
            <div className="flex items-center gap-2">
              <Badge tone="accent" showIcon>Package-Isolated Tutor</Badge>
              <Badge tone="neutral">{activePack.display_name}</Badge>
            </div>
          }
          title="Vidwan AI Coach"
          subtitle={`Focused tutoring strictly scoped to ${activePack.display_name} materials and curriculum boundaries.`}
          actions={
            <Button size="sm" variant="secondary" onClick={resetChat} disabled={loading}>
              <RotateCcw className="w-3.5 h-3.5" /> New {activePack.display_name} Thread
            </Button>
          }
        />

        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-4 space-y-4">
            <div className="surface p-5 space-y-3">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                Suggested Prompts ({activePack.display_name})
              </div>
              <div className="space-y-2">
                {suggestions.map((p) => (
                  <button
                    key={p}
                    type="button"
                    disabled={loading}
                    onClick={() => sendMessage(p)}
                    className="w-full text-left p-3 bg-[var(--paper)] border border-[var(--line)] hover:border-[var(--accent)] text-xs text-[var(--ink)] transition-colors cursor-pointer disabled:opacity-60"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>

            <div className="surface p-4 text-xs text-[var(--ink-soft)] space-y-2.5">
              <div className="font-semibold text-[var(--ink)] inline-flex items-center gap-1.5">
                <Shield className="w-3.5 h-3.5 text-[var(--signal)]" /> Active Context &amp; Safety
              </div>
              <p>Track: <strong className="text-[var(--ink)]">{activePack.display_name}</strong></p>
              <p>Profile: {activePack.safety_profile}</p>
              <div className="pt-1">
                <label htmlFor="coach-module" className="block text-[11px] font-medium text-[var(--ink)] mb-1">
                  Module Context
                </label>
                <select
                  id="coach-module"
                  value={selectedModule}
                  onChange={(e) => setSelectedModule(e.target.value)}
                  className="w-full h-8 border border-[var(--line)] bg-[var(--paper-raised)] px-2 text-xs text-[var(--ink)]"
                >
                  {allowedModules.map((mod) => (
                    <option key={mod} value={mod}>
                      {mod}
                    </option>
                  ))}
                </select>
              </div>
              <div className="pt-2 border-t border-[var(--line)] space-y-1.5">
                <div className="font-semibold text-[var(--ink)] inline-flex items-center gap-1.5">
                  <Cpu className="w-3.5 h-3.5 text-[var(--accent)]" /> AI Engine Status
                </div>
                {tutorHealth?.reachable && tutorHealth?.ai_available ? (
                  <Badge tone="success" showIcon>
                    general-ai-coach ·{" "}
                    {(tutorHealth.providers || [])
                      .filter((p) => p.available)
                      .map((p) => p.id)
                      .join(" / ") ||
                      tutorHealth.default_provider ||
                      "ready"}
                  </Badge>
                ) : (
                  <Badge tone="warning">Fallback Mode</Badge>
                )}
              </div>
            </div>

            {recentSessions.length > 0 && (
              <div className="surface p-4 text-xs space-y-2">
                <div className="font-semibold text-[var(--ink)] inline-flex items-center gap-1.5">
                  <History className="w-3.5 h-3.5 text-[var(--accent)]" /> Saved {activePack.display_name} Sessions
                </div>
                <div className="space-y-1">
                  {recentSessions.slice(0, 4).map((s) => (
                    <button
                      key={s.session_id}
                      type="button"
                      onClick={() => resumeSavedSession(s.session_id)}
                      className={`w-full text-left px-2.5 py-1.5 border text-[11px] flex items-center justify-between cursor-pointer ${
                        activeThread.sessionId === s.session_id
                          ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--ink)] font-semibold"
                          : "border-[var(--line)] bg-[var(--paper)] text-[var(--ink-soft)] hover:text-[var(--ink)]"
                      }`}
                    >
                      <span className="truncate">{s.module} session</span>
                      <span className="font-mono text-[10px]">Resume</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="lg:col-span-8 surface p-5 flex flex-col h-[560px]">
            <div className="flex-1 overflow-y-auto space-y-3 pr-1">
              {activeThread.messages.map((m, idx) => (
                <div
                  key={idx}
                  className={`p-3.5 text-sm max-w-[88%] ${
                    m.role === "user"
                      ? "ml-auto bg-[#142D43] text-white"
                      : "bg-[var(--paper)] border border-[var(--line)] text-[var(--ink)] space-y-2"
                  }`}
                >
                  <div className="text-[10px] font-semibold uppercase tracking-wider opacity-80 flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1">
                      {m.role === "assistant" && <Sparkles className="w-3 h-3 text-[var(--signal)]" />}
                      {m.role === "user" ? "You" : `${activePack.display_name} Coach`}
                    </span>
                    {m.role === "assistant" && (
                      <StatusTag status={m.status} evidenceLevel={m.meta?.evidence_level} />
                    )}
                  </div>

                  <p className="whitespace-pre-line leading-relaxed">{m.answer}</p>

                  {m.explanation && (
                    <p className="text-xs text-[var(--ink-soft)] whitespace-pre-line border-t border-[var(--line)] pt-2">
                      {m.explanation}
                    </p>
                  )}

                  {Array.isArray(m.steps) && m.steps.length > 0 && (
                    <ol className="list-decimal list-inside space-y-1 text-xs text-[var(--ink)] bg-[var(--paper-raised)] border border-[var(--line)] p-2.5">
                      {m.steps.map((st, sIdx) => (
                        <li key={sIdx} className="leading-snug">{st}</li>
                      ))}
                    </ol>
                  )}

                  {Array.isArray(m.sources) && m.sources.length > 0 && (
                    <div className="pt-1 flex flex-wrap gap-1.5">
                      {m.sources.map((src, sIdx) => (
                        <span
                          key={src.id || sIdx}
                          className="inline-flex items-center gap-1 px-2 py-0.5 text-[10px] bg-[var(--signal-soft)] text-[var(--signal)] border border-[var(--signal)]/30"
                        >
                          <BookOpen className="w-3 h-3 shrink-0" />
                          <span className="truncate max-w-[240px]">
                            {src.topic}: {src.title}
                          </span>
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
              className="pt-4 mt-3 border-t border-[var(--line)] flex gap-2"
            >
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={loading}
                placeholder={`Ask your ${activePack.display_name} coach...`}
                className="flex-1 h-10 border border-[var(--line)] px-3.5 text-sm bg-[var(--paper-raised)]"
              />
              <Button type="submit" variant="brand" loading={loading} disabled={loading || !input.trim()}>
                <Send className="w-4 h-4" /> Send
              </Button>
            </form>
          </div>
        </div>
      </div>
    </AppShell>
  );
}

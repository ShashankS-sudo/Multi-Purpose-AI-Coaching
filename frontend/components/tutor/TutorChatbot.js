"use client";

import { useEffect, useRef, useState } from "react";
import {
  Bot,
  CheckCircle2,
  Code2,
  AlertCircle,
  Loader2,
  RotateCcw,
  Send,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import { apiRequest } from "@/lib/apiRequest";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

const CODING_STARTER_PROMPTS = [
  "Help me break down the problem",
  "What edge cases should I handle?",
  "Can you review my current approach without spoiling code?",
];

function buildOpeningMessage(mode, itemTitle, itemSubtitle) {
  if (mode === "coding") {
    return (
      `Connected to Socratic Coding Tutor for ${itemTitle}` +
      (itemSubtitle ? ` (${itemSubtitle})` : "") +
      ". Ask about constraints, brute-force vs optimal strategy, edge cases, or toggle \"Include editor code\" for targeted feedback."
    );
  }
  return (
    `Ready to evaluate your answer for ${itemTitle}.` +
    (itemSubtitle ? `\n\nQuestion: ${itemSubtitle}` : "") +
    "\n\nWrite your structured answer below — Tutor Engine will score correctness, completeness, clarity, and highlight any missing concepts."
  );
}

export default function TutorChatbot({
  mode = "coding",
  itemId,
  itemTitle = "",
  itemSubtitle = "",
  codingContext = null,
}) {
  const isCoding = mode === "coding";
  const basePath = isCoding ? "/api/tutor/coding" : "/api/tutor/interview";

  const [providers, setProviders] = useState([]);
  const [defaultProvider, setDefaultProvider] = useState("ollama");
  const [aiProvider, setAiProvider] = useState("auto");
  const [sessionId, setSessionId] = useState(null);
  const [providerLabel, setProviderLabel] = useState("");
  const [serverSolved, setServerSolved] = useState(false);
  const [includeCode, setIncludeCode] = useState(true);

  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [initializing, setInitializing] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const listRef = useRef(null);

  useEffect(() => {
    let cancelled = false;
    apiRequest("/api/tutor/providers", { allowMock: false, skipCache: true })
      .then((res) => {
        if (cancelled || !res) return;
        setDefaultProvider(res.default_provider || "ollama");
        setProviders(Array.isArray(res.providers) ? res.providers : []);
      })
      .catch(() => {
        // Provider metadata optional; session creation surfaces real errors
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!itemId) return;
    let cancelled = false;

    async function initSession() {
      setInitializing(true);
      setError("");
      setSessionId(null);
      setServerSolved(false);
      setMessages([
        {
          role: "assistant",
          text: buildOpeningMessage(mode, itemTitle, itemSubtitle),
          isIntro: true,
        },
      ]);

      try {
        const body = isCoding
          ? { problem_id: itemId, ai_provider: aiProvider === "auto" ? null : aiProvider }
          : { question_id: itemId, ai_provider: aiProvider === "auto" ? null : aiProvider };

        const res = await apiRequest(`${basePath}/sessions`, {
          method: "POST",
          allowMock: false,
          body,
        });
        if (cancelled) return;
        setSessionId(res.session_id);
        setProviderLabel(res.ai_provider_label || res.ai_provider || "");
        setServerSolved(Boolean(res.solved));
      } catch (err) {
        if (cancelled) return;
        setError(err?.message || "Tutor Engine unavailable. Ensure :8001 and :8000 are running.");
      } finally {
        if (!cancelled) setInitializing(false);
      }
    }

    initSession();
    return () => {
      cancelled = true;
    };
  }, [mode, isCoding, basePath, itemId, itemTitle, itemSubtitle, aiProvider]);

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages, sending]);

  async function sendMessage(rawText) {
    const clean = (rawText ?? input).trim();
    if (!clean || sending || initializing || !itemId) return;

    setInput("");
    setError("");
    setMessages((prev) => [...prev, { role: "user", text: clean }]);
    setSending(true);

    try {
      let activeSid = sessionId;
      if (!activeSid) {
        const createBody = isCoding
          ? { problem_id: itemId, ai_provider: aiProvider === "auto" ? null : aiProvider }
          : { question_id: itemId, ai_provider: aiProvider === "auto" ? null : aiProvider };
        const created = await apiRequest(`${basePath}/sessions`, {
          method: "POST",
          allowMock: false,
          body: createBody,
        });
        activeSid = created.session_id;
        setSessionId(activeSid);
        setProviderLabel(created.ai_provider_label || created.ai_provider || "");
        setServerSolved(Boolean(created.solved));
      }

      const chatBody = isCoding
        ? {
            problem_id: itemId,
            message: clean,
            language: codingContext?.language || "python",
            user_code: codingContext?.code || "",
            include_code: Boolean(includeCode && (codingContext?.code || "").trim()),
            ai_provider: aiProvider === "auto" ? null : aiProvider,
          }
        : {
            question_id: itemId,
            message: clean,
            ai_provider: aiProvider === "auto" ? null : aiProvider,
          };

      const res = await apiRequest(`${basePath}/sessions/${activeSid}/chat`, {
        method: "POST",
        allowMock: false,
        body: chatBody,
      });

      if (res?.session_id) setSessionId(res.session_id);
      if (res?.ai_provider_label || res?.ai_provider) {
        setProviderLabel(res.ai_provider_label || res.ai_provider);
      }
      if (typeof res?.solved === "boolean") setServerSolved(res.solved);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res?.reply || "Received empty response from Tutor Engine.",
          evaluation: res?.evaluation || null,
        },
      ]);
    } catch (err) {
      const msg = err?.message || "Failed to get response from Tutor Engine.";
      setError(msg);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: `Error: ${msg}`,
          isError: true,
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  async function handleReset() {
    if (sending || initializing) return;
    setError("");
    if (sessionId) {
      try {
        await apiRequest(`${basePath}/sessions/${sessionId}/clear`, {
          method: "POST",
          allowMock: false,
        });
      } catch {
        // Still reset local thread if session expired on engine
      }
    }
    setMessages([
      {
        role: "assistant",
        text: buildOpeningMessage(mode, itemTitle, itemSubtitle),
        isIntro: true,
      },
    ]);
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  const selectableProviders = providers.filter((p) => p.enabled && p.available);

  return (
    <div className="surface-strong overflow-hidden flex flex-col">
      {/* Header */}
      <div className="px-4 py-3 border-b border-[var(--ink)] bg-[var(--paper)] flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--ink)]">
            <Bot className="w-4 h-4 text-[var(--accent)]" />
            {isCoding ? "Socratic Coding Tutor" : "AI Interview Coach"}
          </span>
          {sessionId ? (
            <Badge tone="success" showIcon>
              {providerLabel || "Tutor Engine Connected"}
            </Badge>
          ) : initializing ? (
            <Badge tone="neutral">Connecting...</Badge>
          ) : (
            <Badge tone="danger" showIcon>
              Offline
            </Badge>
          )}
          {isCoding && (
            <Badge tone={serverSolved ? "success" : "accent"}>
              <ShieldCheck className="w-3 h-3" />
              {serverSolved ? "Solved · Solution Chat Unlocked" : "Guardrail Active · No Full Spoilers"}
            </Badge>
          )}
        </div>

        <div className="flex items-center gap-2">
          <select
            aria-label="Tutor Engine AI Provider"
            value={aiProvider}
            onChange={(e) => setAiProvider(e.target.value)}
            disabled={sending}
            className="h-8 rounded-none border border-[var(--line)] bg-[var(--paper-raised)] px-2 text-xs font-medium text-[var(--ink)] focus:outline-none focus:border-[var(--ink)]"
          >
            <option value="auto">Auto ({defaultProvider})</option>
            {selectableProviders.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label || p.id}
              </option>
            ))}
          </select>

          <Button size="sm" variant="secondary" onClick={handleReset} disabled={sending || initializing}>
            <RotateCcw className="w-3.5 h-3.5" /> Reset
          </Button>
        </div>
      </div>

      {/* Messages */}
      <div ref={listRef} className="p-4 space-y-3 overflow-y-auto h-[340px] bg-[var(--paper-raised)]">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
            <div
              className={`max-w-[88%] rounded-none px-3.5 py-2.5 text-xs sm:text-sm whitespace-pre-wrap leading-relaxed ${
                m.role === "user"
                  ? "bg-[var(--ink)] text-white"
                  : m.isError
                  ? "bg-[var(--danger-soft)] border border-[var(--danger)] text-[var(--danger)]"
                  : "bg-[var(--paper)] border border-[var(--line)] text-[var(--ink)]"
              }`}
            >
              {m.text}
            </div>

            {m.evaluation && (
              <div className="mt-2 w-full max-w-[92%] rounded-none border border-[var(--ink)] bg-[var(--paper-raised)] p-3 space-y-2 text-xs">
                <div className="flex flex-wrap items-center gap-1.5 pb-1.5 border-b border-[var(--line)]">
                  <Badge tone="accent" className="tnum">Score: {m.evaluation.score}/100</Badge>
                  <Badge tone={m.evaluation.accepted ? "success" : "warning"} showIcon>
                    {m.evaluation.accepted
                      ? `Accepted (>=${m.evaluation.threshold})`
                      : `Needs Work (<${m.evaluation.threshold})`}
                  </Badge>
                  <Badge tone="neutral" className="tnum">Attempt #{m.evaluation.attempt}</Badge>
                </div>

                {Array.isArray(m.evaluation.correct_concepts) && m.evaluation.correct_concepts.length > 0 && (
                  <div className="text-[var(--signal)] flex items-start gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                    <span>
                      <strong>Covered:</strong> {m.evaluation.correct_concepts.join(" · ")}
                    </span>
                  </div>
                )}

                {Array.isArray(m.evaluation.missing_concepts) && m.evaluation.missing_concepts.length > 0 && (
                  <div className="text-[#92400E] flex items-start gap-1.5">
                    <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                    <span>
                      <strong>Missing:</strong> {m.evaluation.missing_concepts.join(" · ")}
                    </span>
                  </div>
                )}

                {Array.isArray(m.evaluation.incorrect_concepts) && m.evaluation.incorrect_concepts.length > 0 && (
                  <div className="text-[var(--danger)] flex items-start gap-1.5">
                    <XCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                    <span>
                      <strong>Incorrect:</strong> {m.evaluation.incorrect_concepts.join(" · ")}
                    </span>
                  </div>
                )}

                {m.evaluation.suggested_improvement && (
                  <div className="pt-1.5 border-t border-[var(--line)] text-[var(--ink-soft)]">
                    <strong className="text-[var(--ink)]">Next step:</strong> {m.evaluation.suggested_improvement}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}

        {sending && (
          <div className="inline-flex items-center gap-2 px-3 py-2 rounded-none bg-[var(--paper)] border border-[var(--line)] text-xs text-[var(--ink-soft)]">
            <Loader2 className="w-3.5 h-3.5 animate-spin text-[var(--accent)]" />
            Tutor Engine is thinking...
          </div>
        )}
      </div>

      {/* Footer / Controls */}
      <div className="p-3 border-t border-[var(--line)] bg-[var(--paper)] space-y-2.5">
        {isCoding && (
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-1.5">
              {CODING_STARTER_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  disabled={sending || initializing}
                  onClick={() => sendMessage(prompt)}
                  className="px-2.5 py-1 rounded-none border border-[var(--line)] bg-[var(--paper-raised)] text-[11px] font-medium text-[var(--ink-soft)] hover:text-[var(--ink)] hover:border-[var(--ink)] cursor-pointer disabled:opacity-50 transition-colors"
                >
                  <Sparkles className="w-3 h-3 inline mr-1 text-[var(--accent)]" />
                  {prompt}
                </button>
              ))}
            </div>

            <label className="inline-flex items-center gap-1.5 text-xs text-[var(--ink-soft)] cursor-pointer select-none">
              <input
                type="checkbox"
                checked={includeCode}
                onChange={(e) => setIncludeCode(e.target.checked)}
                className="accent-[var(--ink)]"
              />
              <Code2 className="w-3.5 h-3.5" />
              Include editor code
            </label>
          </div>
        )}

        {error && (
          <p className="text-xs text-[var(--danger)]">{error}</p>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="flex gap-2 items-end"
        >
          <textarea
            rows={2}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={sending || initializing || !itemId}
            placeholder={
              isCoding
                ? "Ask the Socratic Coding Tutor about this problem (Enter to send, Shift+Enter for newline)..."
                : "Write or refine your answer to the interview question above (Enter to send)..."
            }
            className="flex-1 rounded-none border border-[var(--line)] bg-[var(--paper-raised)] px-3 py-2 text-xs sm:text-sm text-[var(--ink)] focus:outline-none focus:border-[var(--ink)] resize-none"
          />
          <Button
            type="submit"
            variant="brand"
            disabled={sending || initializing || !input.trim() || !itemId}
            loading={sending}
          >
            <Send className="w-4 h-4" /> Send
          </Button>
        </form>
      </div>
    </div>
  );
}

"use client";

import { useState } from "react";
import { Sparkles, Send, RotateCcw, Shield } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

const PROMPTS_BY_PACK = {
  placement_engineering: [
    "Explain virtual memory paging vs segmentation concisely.",
    "Compare B-Tree and Hash indexes in DBMS.",
    "Walk through deadlock prevention strategies in OS.",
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

export default function CoachPage() {
  const { activePack, regionalLanguage, notify } = useApp();
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: `Focused ${activePack.display_name} AI Coach ready. Pick a suggested prompt or ask a topic question below.`,
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const suggestions = PROMPTS_BY_PACK[activePack.pack_id] || PROMPTS_BY_PACK.placement_engineering;

  async function sendMessage(textToSend) {
    const prompt = (textToSend ?? input).trim();
    if (!prompt || loading) return;
    if (!textToSend) setInput("");

    setMessages((m) => [...m, { role: "user", text: prompt }]);
    setLoading(true);

    try {
      if (activePack.pack_id === "school_revision") {
        const res = await apiRequest("/api/school/tutor", {
          method: "POST",
          allowMock: false,
          body: { message: prompt, topic: "CBSE Class 9-10 Maths" },
        });
        setMessages((m) => [
          ...m,
          { role: "assistant", text: res.answer || res.refusal_reason || "Let's stay focused on Class 9–10 Maths." },
        ]);
      } else if (activePack.pack_id === "adult_english") {
        let sid = sessionId;
        if (!sid) {
          const started = await apiRequest("/api/english/roleplay/start", {
            method: "POST",
            allowMock: false,
            body: {},
          }).catch(() => null);
          if (started?.session_id) {
            sid = started.session_id;
            setSessionId(sid);
          }
        }
        if (sid) {
          const turn = await apiRequest(`/api/english/roleplay/${sid}/turn`, {
            method: "POST",
            allowMock: false,
            body: { message: prompt },
          });
          const reply = [turn.ai_reply, turn.regional_tip ? `Regional tip: ${turn.regional_tip}` : ""]
            .filter(Boolean)
            .join("\n\n");
          setMessages((m) => [...m, { role: "assistant", text: reply }]);
        } else {
          const bridge = await apiRequest("/api/english/bridge-phrase", {
            method: "POST",
            body: { phrase: prompt, learning_mode: "regional_bridge", language: regionalLanguage },
          });
          setMessages((m) => [
            ...m,
            {
              role: "assistant",
              text: `Simple English: ${bridge.simple_english}\nPolite: ${bridge.polite_english}\n${bridge.regional_explanation || ""}`,
            },
          ]);
        }
      } else {
        let sid = sessionId;
        if (!sid) {
          const started = await apiRequest("/api/interview/session/start", {
            method: "POST",
            allowMock: false,
            body: { subject: "OOP" },
          });
          sid = started.session_id;
          setSessionId(sid);
        }
        const ans = await apiRequest(`/api/interview/session/${sid}/answer`, {
          method: "POST",
          allowMock: false,
          body: { answer: prompt },
        });
        setMessages((m) => [
          ...m,
          { role: "assistant", text: [ans.ai_feedback, ans.next_question ? `Follow-up: ${ans.next_question}` : ""].filter(Boolean).join("\n\n") },
        ]);
      }
    } catch (err) {
      const msg =
        err?.status === 401
          ? "Please sign in with OTP to run authenticated coaching turns."
          : err?.message || "Coach gateway temporarily unavailable.";
      notify(msg, "error");
      setMessages((m) => [...m, { role: "assistant", text: msg }]);
    } finally {
      setLoading(false);
    }
  }

  function resetChat() {
    setSessionId(null);
    setMessages([
      {
        role: "assistant",
        text: `Conversation cleared. Scoped ${activePack.display_name} Coach ready.`,
      },
    ]);
  }

  return (
    <AppShell>
      <div className="space-y-5">
        <PageHeader
          badge={
            <div className="flex items-center gap-2">
              <Badge tone="brand" showIcon>Scoped AI Gateway</Badge>
              <Badge tone="neutral">{activePack.display_name}</Badge>
            </div>
          }
          title="Vidhwan AI Coach"
          subtitle="Focused tutoring aligned strictly with your active track and guardrails."
          actions={
            <Button size="sm" variant="secondary" onClick={resetChat}>
              <RotateCcw className="w-3.5 h-3.5" /> Clear Thread
            </Button>
          }
        />

        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-4 space-y-4">
            <div className="surface p-5 space-y-3">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                Suggested Prompts
              </div>
              <div className="space-y-2">
                {suggestions.map((p) => (
                  <button
                    key={p}
                    type="button"
                    onClick={() => sendMessage(p)}
                    className="w-full text-left p-3 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] hover:border-[var(--accent)] text-xs text-[var(--ink)] transition-colors cursor-pointer"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>

            <div className="surface p-4 text-xs text-[var(--ink-soft)] space-y-1.5">
              <div className="font-semibold text-[var(--ink)] inline-flex items-center gap-1.5">
                <Shield className="w-3.5 h-3.5 text-[var(--signal)]" /> Active Context &amp; Safety
              </div>
              <p>Track: {activePack.display_name}</p>
              <p>Profile: {activePack.safety_profile}</p>
            </div>
          </div>

          <div className="lg:col-span-8 surface p-5 flex flex-col h-[560px]">
            <div className="flex-1 overflow-y-auto space-y-3 pr-1">
              {messages.map((m, idx) => (
                <div
                  key={idx}
                  className={`p-3.5 rounded-[var(--radius-md)] text-sm whitespace-pre-line max-w-[85%] ${
                    m.role === "user"
                      ? "ml-auto bg-[#142D43] text-white"
                      : "bg-[var(--paper)] border border-[var(--line)] text-[var(--ink)]"
                  }`}
                >
                  <div className="text-[10px] font-semibold uppercase tracking-wider opacity-70 mb-1 flex items-center gap-1">
                    {m.role === "assistant" && <Sparkles className="w-3 h-3 text-[var(--signal)]" />}
                    {m.role === "user" ? "You" : "Vidhwan Coach"}
                  </div>
                  {m.text}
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
                className="flex-1 h-10 rounded-[var(--radius-md)] border border-[var(--line)] px-3.5 text-sm bg-[var(--paper-raised)]"
              />
              <Button type="submit" variant="brand" loading={loading} disabled={!input.trim()}>
                <Send className="w-4 h-4" /> Send
              </Button>
            </form>
          </div>
        </div>
      </div>
    </AppShell>
  );
}

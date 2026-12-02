"use client";

import { useEffect, useState } from "react";
import { Volume2, Languages, CheckCircle2, Mic, ArrowLeft, ArrowRight } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest, resolveBackendUrl } from "@/lib/apiRequest";
import {
  INDIAN_STATES,
  SARVAM_LANGUAGES,
  getStateDefaultLanguage,
  isRouteSupportedForPack,
} from "@/config/packs";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Select, Input } from "@/components/ui/Input";
import { Tabs } from "@/components/ui/Tabs";
import { LoadingSkeleton } from "@/components/ui/Feedback";

export default function PracticePage() {
  const {
    hydrated,
    isAuthenticated,
    activePack,
    userState,
    learningMode,
    regionalLanguage,
    updateLocalePreference,
    notify,
  } = useApp();

  const [tab, setTab] = useState("lessons");
  const [lessons, setLessons] = useState([]);
  const [vocab, setVocab] = useState([]);
  const [lessonIdx, setLessonIdx] = useState(0);
  const [loading, setLoading] = useState(true);
  const [translated, setTranslated] = useState("");
  const [translating, setTranslating] = useState(false);

  // Voice & Regional Phrase Coach
  const [phrase, setPhrase] = useState("");
  const [bridgeOut, setBridgeOut] = useState(null);
  const [spoken, setSpoken] = useState("");
  const [evalRes, setEvalRes] = useState(null);

  const routeSupported =
    hydrated && isAuthenticated && isRouteSupportedForPack(activePack.pack_id, "/practice");

  useEffect(() => {
    if (!routeSupported) {
      setLessons([]);
      setVocab([]);
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    const endpoint =
      activePack.pack_id === "school_revision"
        ? "/api/school/overview"
        : "/api/english/overview";
    apiRequest(endpoint)
      .then((res) => {
        if (!active) return;
        const rawLessons = res?.lessons || [];
        const normalized = rawLessons.map((l, idx) => {
          let title = l.title || l.content?.title || "";
          let explanation = l.explanation || l.summary || l.content?.explanation || l.content?.summary || "";
          if (typeof l.content === "string") {
            const lines = l.content.split(/\r?\n/).map((ln) => ln.trim()).filter(Boolean);
            if (!title && lines.length > 0 && lines[0].startsWith("#")) {
              title = lines[0].replace(/^#+\s*/, "");
              explanation = lines.slice(1).join("\n");
            } else if (!explanation) {
              explanation = l.content;
            }
          }
          if (!title) title = (l.node_id || `Lesson ${idx + 1}`).replace(/_/g, " ");
          return {
            id: l.id || `les_${idx}`,
            title,
            explanation,
            duration_min: l.duration_min || l.content?.duration_min || 5,
          };
        });
        setLessons(normalized);
        setVocab(res?.vocabulary || []);
        setLessonIdx(0);
        setTranslated("");
      })
      .catch(() => {
        if (!active) return;
        setLessons([]);
        setVocab([]);
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [activePack.pack_id, routeSupported]);

  const currentLesson = lessons[lessonIdx];

  async function handleTranslate() {
    if (!currentLesson) return;
    setTranslating(true);
    try {
      const target = regionalLanguage && regionalLanguage !== "en-IN" ? regionalLanguage : "hi-IN";
      const text = `${currentLesson.title || ""}. ${currentLesson.explanation || currentLesson.summary || ""}`;
      const res = await apiRequest("/api/english/translate", {
        method: "POST",
        body: { text, target_language: target, source_language: "en-IN" },
      });
      setTranslated(res?.translated_text || res?.translation || "Translation ready.");
    } catch {
      notify("Translation temporarily unavailable.", "error");
    } finally {
      setTranslating(false);
    }
  }

  async function handleSpeak(text, lang = "en-IN") {
    if (!text) return;
    try {
      const res = await apiRequest("/api/english/tts", {
        method: "POST",
        body: { text, language_code: lang, voice_id: "indian_female", provider: "auto" },
      });
      if (res?.audio_url) {
        new Audio(resolveBackendUrl(res.audio_url)).play().catch(() => {});
        return;
      }
    } catch {}
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.speak(new SpeechSynthesisUtterance(text));
    }
  }

  async function handleBridge(e) {
    e.preventDefault();
    if (!phrase.trim()) return;
    const res = await apiRequest("/api/english/bridge-phrase", {
      method: "POST",
      body: { phrase: phrase.trim(), learning_mode: learningMode, language: regionalLanguage },
    });
    setBridgeOut(res);
  }

  async function handleEvalSpeaking(e) {
    e.preventDefault();
    const expected = currentLesson?.title || "Good morning, how can I help you today?";
    const res = await apiRequest("/api/english/speaking/evaluate", {
      method: "POST",
      body: {
        expected_text: expected,
        transcribed_text: spoken.trim(),
        learning_mode: learningMode,
        language: regionalLanguage,
      },
    });
    setEvalRes(res);
  }

  if (!routeSupported) {
    return (
      <AppShell>
        <div className="p-6 text-xs text-[var(--ink-soft)]">
          Guided Practice &amp; Regional Bridge belongs to Adult English and School Revision.
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          badge={<Badge tone="accent">{activePack.display_name}</Badge>}
          title="Guided Practice & Regional Bridge"
          subtitle="Learn via structured micro-lessons and bilingual coaching in English, Hindi, and Kannada."
          actions={
            <Tabs
              activeId={tab}
              onChange={setTab}
              items={[
                { id: "lessons", label: `Micro-Lessons (${lessons.length})` },
                { id: "bridge", label: "Sarvam Regional Coach" },
                ...(vocab.length > 0 ? [{ id: "vocab", label: `Vocabulary (${vocab.length})` }] : []),
              ]}
            />
          }
        />

        {/* Indian State & Regional Mode Bar */}
        <div className="surface p-4 grid sm:grid-cols-3 gap-3 items-end">
          <Select
            id="p-state"
            label="Indian State / UT"
            value={userState}
            onChange={(e) => {
              const st = e.target.value;
              updateLocalePreference({ state: st, language: getStateDefaultLanguage(st) });
            }}
          >
            {INDIAN_STATES.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </Select>

          <Select
            id="p-lang"
            label="Bridge Language (Sarvam AI)"
            value={regionalLanguage}
            onChange={(e) => updateLocalePreference({ language: e.target.value })}
          >
            {SARVAM_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>{l.label} ({l.nativeLabel})</option>
            ))}
          </Select>

          <div className="flex gap-2">
            {["regional_bridge", "direct_english"].map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => updateLocalePreference({ learningMode: m })}
                className={`flex-1 h-9 rounded-[var(--radius-md)] border text-xs font-medium cursor-pointer ${
                  learningMode === m
                    ? "bg-[var(--accent-soft)] border-[var(--accent)] text-[var(--accent)]"
                    : "bg-[var(--paper)] border-[var(--line)] text-[var(--ink-soft)]"
                }`}
              >
                {m === "regional_bridge" ? "Regional Bridge" : "Direct English"}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <LoadingSkeleton rows={3} />
        ) : tab === "lessons" && currentLesson ? (
          <div className="surface p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <Badge tone="neutral">
                Lesson {lessonIdx + 1} of {lessons.length} · {currentLesson.duration_min || 5} mins
              </Badge>
              <div className="flex items-center gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setLessonIdx((i) => (i - 1 + lessons.length) % lessons.length);
                    setTranslated("");
                  }}
                >
                  <ArrowLeft className="w-3.5 h-3.5" /> Prev
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setLessonIdx((i) => (i + 1) % lessons.length);
                    setTranslated("");
                  }}
                >
                  Next <ArrowRight className="w-3.5 h-3.5" />
                </Button>
              </div>
            </div>

            <div>
              <h2 className="font-display text-xl font-bold text-[var(--ink)]">{currentLesson.title}</h2>
              <p className="text-sm text-[var(--ink-soft)] mt-2 leading-relaxed">
                {currentLesson.explanation || currentLesson.summary}
              </p>
            </div>

            <div className="flex flex-wrap gap-2.5">
              <Button
                size="sm"
                variant="secondary"
                onClick={() => handleSpeak(`${currentLesson.title}. ${currentLesson.explanation || currentLesson.summary || ""}`)}
              >
                <Volume2 className="w-3.5 h-3.5" /> Listen Slowly
              </Button>
              <Button size="sm" variant="primary" loading={translating} onClick={handleTranslate}>
                <Languages className="w-3.5 h-3.5" /> Explain in {regionalLanguage === "en-IN" ? "Hindi" : regionalLanguage}
              </Button>
            </div>

            {translated && (
              <div className="p-4 rounded-[var(--radius-md)] bg-[var(--accent-soft)] text-sm text-[var(--ink)] leading-relaxed">
                {translated}
              </div>
            )}
          </div>
        ) : tab === "vocab" ? (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {vocab.slice(0, 18).map((v, i) => (
              <div key={v.id || i} className="surface p-4 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm text-[var(--ink)]">{v.word}</span>
                  <button
                    type="button"
                    onClick={() => handleSpeak(`${v.word}. ${v.definition || ""}`)}
                    className="text-[var(--accent)] hover:underline text-xs inline-flex items-center gap-1 cursor-pointer"
                  >
                    <Volume2 className="w-3.5 h-3.5" /> Hear
                  </button>
                </div>
                <p className="text-xs text-[var(--ink-soft)]">{v.definition}</p>
              </div>
            ))}
          </div>
        ) : (
          <div className="grid lg:grid-cols-2 gap-6">
            <form onSubmit={handleBridge} className="surface p-5 space-y-4">
              <h2 className="text-sm font-semibold text-[var(--ink)]">Regional-to-English Phrase Coach</h2>
              <Input
                id="bridge-phrase"
                label="Type or paste a regional/Hinglish sentence"
                value={phrase}
                onChange={(e) => setPhrase(e.target.value)}
                placeholder="e.g., मुझे नया बैंक खाता खोलना है"
              />
              <Button type="submit" variant="brand" size="sm">Convert to English</Button>

              {bridgeOut && (
                <div className="p-4 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] space-y-2 text-xs">
                  {bridgeOut.simple_english && (
                    <div>
                      <div className="font-semibold text-[var(--ink)]">Simple English</div>
                      <p className="text-[var(--ink-soft)]">{bridgeOut.simple_english}</p>
                    </div>
                  )}
                  {bridgeOut.polite_english && (
                    <div>
                      <div className="font-semibold text-[var(--signal)]">Polite English</div>
                      <p className="text-[var(--ink-soft)]">{bridgeOut.polite_english}</p>
                    </div>
                  )}
                  {bridgeOut.regional_explanation && (
                    <p className="pt-1 border-t border-[var(--line)] text-[var(--ink-soft)]">
                      {bridgeOut.regional_explanation}
                    </p>
                  )}
                </div>
              )}
            </form>

            <form onSubmit={handleEvalSpeaking} className="surface p-5 space-y-4">
              <h2 className="text-sm font-semibold text-[var(--ink)]">Guided Pronunciation &amp; Clarity Check</h2>
              <div className="p-3 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] text-xs text-[var(--ink)]">
                Prompt: &ldquo;{currentLesson?.title || "Good morning, how can I help you today?"}&rdquo;
              </div>
              <Input
                id="speak-input"
                label="Type or dictate what you practised"
                value={spoken}
                onChange={(e) => setSpoken(e.target.value)}
                placeholder="Good morning how can I help you"
              />
              <Button type="submit" variant="primary" size="sm">
                <Mic className="w-3.5 h-3.5" /> Check Clarity
              </Button>
              {evalRes && (
                <div className="p-3.5 rounded-[var(--radius-md)] bg-[var(--signal-soft)] text-xs text-[var(--ink)] space-y-1">
                  <div className="font-semibold inline-flex items-center gap-1 tnum">
                    <CheckCircle2 className="w-3.5 h-3.5 text-[var(--signal)]" /> Match:{" "}
                    {Math.round((evalRes.matched_ratio ?? 0) <= 1 ? (evalRes.matched_ratio ?? 0) * 100 : evalRes.matched_ratio)}%
                  </div>
                  <p>{evalRes.feedback}</p>
                  {evalRes.regional_feedback && <p className="text-[var(--ink-soft)]">{evalRes.regional_feedback}</p>}
                </div>
              )}
            </form>
          </div>
        )}
      </div>
    </AppShell>
  );
}

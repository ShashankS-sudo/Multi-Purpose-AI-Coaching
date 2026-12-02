"use client";

import { useEffect, useRef, useState } from "react";
import { Volume2, Languages, CheckCircle2, Mic, Square, ArrowLeft, ArrowRight, Sparkles, Send } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import PackBoundaryCard from "@/components/access/PackBoundaryCard";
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

  const routeSupported = isRouteSupportedForPack(activePack.pack_id, "/practice");

  // Tutor Engine AI Speaking Studio state
  const [studioLessons, setStudioLessons] = useState([]);
  const [studioProviders, setStudioProviders] = useState([]);
  const [studioProvider, setStudioProvider] = useState("");
  const [studioOnline, setStudioOnline] = useState(null);
  const [selectedStudioLesson, setSelectedStudioLesson] = useState("");
  const [studioSession, setStudioSession] = useState(null);
  const [studioInput, setStudioInput] = useState("");
  const [studioBusy, setStudioBusy] = useState(false);
  const [studioTurnMeta, setStudioTurnMeta] = useState(null);
  const [studioAssessment, setStudioAssessment] = useState(null);
  const [recording, setRecording] = useState(false);
  const mediaRecRef = useRef(null);
  const audioChunksRef = useRef([]);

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

  useEffect(() => {
    if (tab !== "speaking_studio" || studioOnline !== null) return;
    Promise.all([
      apiRequest("/api/tutor/speaking/lessons", { allowMock: false, skipCache: true }),
      apiRequest("/api/tutor/providers", { allowMock: false, skipCache: true }),
    ])
      .then(([lesRes, provRes]) => {
        const list = lesRes?.lessons || [];
        setStudioLessons(list);
        if (list[0]) setSelectedStudioLesson(list[0].id);
        const provs = provRes?.providers || [];
        setStudioProviders(provs);
        const def = provs.find((p) => p.available)?.id || provRes?.default_provider || "ollama";
        setStudioProvider(def);
        setStudioOnline(true);
      })
      .catch(() => setStudioOnline(false));
  }, [tab, studioOnline]);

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

  function playTtsDescriptor(tts, fallbackText = "") {
    if (tts?.mode === "audio" && tts?.audio_url) {
      new Audio(resolveBackendUrl(tts.audio_url)).play().catch(() => {});
      return;
    }
    const speakText = tts?.text || fallbackText;
    if (speakText && typeof window !== "undefined" && "speechSynthesis" in window) {
      const u = new SpeechSynthesisUtterance(speakText);
      if (tts?.language) u.lang = tts.language;
      if (tts?.rate) u.rate = tts.rate;
      window.speechSynthesis.speak(u);
    }
  }

  async function startStudioSession() {
    if (!selectedStudioLesson || studioBusy) return;
    setStudioBusy(true);
    setStudioTurnMeta(null);
    setStudioAssessment(null);
    try {
      const s = await apiRequest("/api/tutor/speaking/sessions", {
        method: "POST",
        allowMock: false,
        body: {
          lesson_id: selectedStudioLesson,
          ...(studioProvider ? { ai_provider: studioProvider } : {}),
        },
      });
      setStudioSession(s);
    } catch (err) {
      notify(err?.message || "Could not start Speaking Studio session.", "error");
    } finally {
      setStudioBusy(false);
    }
  }

  async function speakStudioPrompt(text) {
    if (!text) return;
    try {
      const res = await apiRequest("/api/tutor/speech/synthesize", {
        method: "POST",
        allowMock: false,
        body: { text },
      });
      playTtsDescriptor(res, text);
    } catch {
      playTtsDescriptor(null, text);
    }
  }

  async function moveStudioSentence(action) {
    if (!studioSession || studioBusy) return;
    setStudioBusy(true);
    try {
      const s = await apiRequest(`/api/tutor/speaking/sessions/${studioSession.session_id}`, {
        method: "PATCH",
        allowMock: false,
        body: { action },
      });
      setStudioSession(s);
    } catch (err) {
      notify(err?.message || "Unable to update sentence.", "error");
    } finally {
      setStudioBusy(false);
    }
  }

  async function sendStudioTurn({ hint = false, audioBlob = null } = {}) {
    if (!studioSession || studioBusy) return;
    const isRepeat = studioSession.mode === "listen_repeat";
    if (isRepeat && !audioBlob) {
      notify("Use Record to practice Listen & Repeat pronunciation.", "info");
      return;
    }
    const text = studioInput.trim();
    if (!isRepeat && !hint && !text && !audioBlob) return;

    setStudioBusy(true);
    try {
      const form = new FormData();
      if (isRepeat) {
        form.append("audio", audioBlob, "recording.webm");
        const res = await apiRequest(`/api/tutor/speaking/sessions/${studioSession.session_id}/repeat`, {
          method: "POST",
          allowMock: false,
          isForm: true,
          body: form,
        });
        if (res?.session) setStudioSession(res.session);
        setStudioTurnMeta({ repeat: res?.feedback });
      } else {
        if (text) form.append("message", text);
        if (audioBlob) form.append("audio", audioBlob, "recording.webm");
        form.append("hint", hint ? "true" : "false");
        form.append("synthesize_reply", "true");
        const res = await apiRequest(`/api/tutor/speaking/sessions/${studioSession.session_id}/conversation`, {
          method: "POST",
          allowMock: false,
          isForm: true,
          body: form,
        });
        setStudioInput("");
        if (res?.session) setStudioSession(res.session);
        setStudioTurnMeta({ conversation: res });
        if (res?.tts) playTtsDescriptor(res.tts, res.reply);
      }
    } catch (err) {
      notify(err?.message || "Speaking turn failed.", "error");
    } finally {
      setStudioBusy(false);
    }
  }

  async function assessStudioSession() {
    if (!studioSession || studioBusy) return;
    setStudioBusy(true);
    try {
      const form = new FormData();
      const res = await apiRequest(`/api/tutor/speaking/sessions/${studioSession.session_id}/assess`, {
        method: "POST",
        allowMock: false,
        isForm: true,
        body: form,
      });
      setStudioAssessment(res);
      if (res?.session) setStudioSession(res.session);
    } catch (err) {
      notify(err?.message || "Send at least one message before assessment.", "error");
    } finally {
      setStudioBusy(false);
    }
  }

  async function toggleRecording() {
    if (recording) {
      mediaRecRef.current?.stop();
      setRecording(false);
      return;
    }
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      notify("Microphone recording requires HTTPS or localhost.", "error");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      audioChunksRef.current = [];
      rec.ondataavailable = (ev) => {
        if (ev.data?.size > 0) audioChunksRef.current.push(ev.data);
      };
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(audioChunksRef.current, { type: rec.mimeType || "audio/webm" });
        if (blob.size > 0) sendStudioTurn({ audioBlob: blob });
      };
      mediaRecRef.current = rec;
      rec.start();
      setRecording(true);
    } catch {
      notify("Microphone permission denied or unavailable.", "error");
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
        <PackBoundaryCard
          routePath="/practice"
          moduleTitle="Guided Practice & Regional Bridge"
          description="Workplace English lessons and CBSE Maths micro-lessons belong to Adult English and School Revision. For Placement Engineering practice, use Aptitude, Coding, Interview, or Resume Review."
        />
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
                { id: "speaking_studio", label: "AI Speaking Studio" },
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
        ) : tab === "speaking_studio" ? (
          <div className="space-y-4">
            {studioOnline === false ? (
              <div className="surface p-6 text-sm text-[var(--ink-soft)]">
                Tutor Engine Speaking Studio is currently offline. Start standalone <code className="font-mono">tutor-engine</code> on port <code className="font-mono">8001</code> to enable offline Whisper STT + Kokoro TTS drills and roleplay assessment.
              </div>
            ) : (
              <div className="grid lg:grid-cols-12 gap-6 items-start">
                <div className="lg:col-span-4 surface p-5 space-y-4">
                  <div className="text-xs font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                    Tutor Engine Session
                  </div>
                  <Select
                    id="studio-lesson"
                    label="Speaking Lesson"
                    value={selectedStudioLesson}
                    onChange={(e) => setSelectedStudioLesson(e.target.value)}
                  >
                    {studioLessons.map((les) => (
                      <option key={les.id} value={les.id}>
                        {les.title} ({les.mode?.replace(/_/g, " ")})
                      </option>
                    ))}
                  </Select>

                  {studioProviders.length > 0 && (
                    <Select
                      id="studio-provider"
                      label="AI Provider"
                      value={studioProvider}
                      onChange={(e) => setStudioProvider(e.target.value)}
                    >
                      {studioProviders.map((p) => (
                        <option key={p.id} value={p.id} disabled={!p.available}>
                          {p.label} {p.available ? "" : "(unavailable)"}
                        </option>
                      ))}
                    </Select>
                  )}

                  <Button variant="brand" size="sm" loading={studioBusy} onClick={startStudioSession} className="w-full">
                    <Sparkles className="w-3.5 h-3.5" /> {studioSession ? "Restart Session" : "Start Speaking Session"}
                  </Button>
                </div>

                <div className="lg:col-span-8 surface p-5 space-y-4">
                  {!studioSession ? (
                    <div className="text-sm text-[var(--ink-soft)]">
                      Choose a Listen &amp; Repeat drill, Guided Conversation, or Roleplay Assessment on the left and click <strong>Start Speaking Session</strong>.
                    </div>
                  ) : (
                    <>
                      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[var(--line)]">
                        <div>
                          <div className="text-sm font-semibold text-[var(--ink)]">{studioSession.lesson?.title}</div>
                          <div className="text-xs text-[var(--ink-soft)]">
                            {studioSession.ai_provider_label} · {studioSession.mode?.replace(/_/g, " ")}
                          </div>
                        </div>
                        <Badge tone={studioSession.completed ? "success" : "accent"} className="tnum">
                          {studioSession.completed ? "Completed" : `Turns: ${studioSession.turn_count}`}
                        </Badge>
                      </div>

                      {studioSession.mode === "listen_repeat" ? (
                        <div className="space-y-4">
                          {(() => {
                            const sents = studioSession.lesson?.sentences || [];
                            const cur = sents[studioSession.sentence_index] || sents[0];
                            return cur ? (
                              <div className="p-4 rounded-none bg-[var(--paper)] border border-[var(--line)] space-y-3">
                                <div className="flex justify-between text-xs text-[var(--ink-soft)] tnum">
                                  <span>Sentence {studioSession.sentence_index + 1} of {studioSession.total_sentences}</span>
                                  <span>{studioSession.completed_sentences?.length || 0} mastered</span>
                                </div>
                                <div className="text-base font-semibold text-[var(--ink)]">{cur.text}</div>
                                <div className="flex flex-wrap gap-2">
                                  <Button size="sm" variant="secondary" onClick={() => speakStudioPrompt(cur.text)}>
                                    <Volume2 className="w-3.5 h-3.5" /> Play Sentence
                                  </Button>
                                  <Button size="sm" variant={recording ? "destructive" : "brand"} loading={studioBusy} onClick={toggleRecording}>
                                    {recording ? <><Square className="w-3.5 h-3.5" /> Stop &amp; Check</> : <><Mic className="w-3.5 h-3.5" /> Record Repeat</>}
                                  </Button>
                                  <Button size="sm" variant="tertiary" onClick={() => moveStudioSentence("prev")}>
                                    <ArrowLeft className="w-3.5 h-3.5" /> Prev
                                  </Button>
                                  <Button size="sm" variant="tertiary" onClick={() => moveStudioSentence("next")}>
                                    Next <ArrowRight className="w-3.5 h-3.5" />
                                  </Button>
                                </div>
                              </div>
                            ) : null;
                          })()}

                          {studioTurnMeta?.repeat && (
                            <div className="p-4 rounded-none bg-[var(--signal-soft)] border border-[var(--signal)] text-xs space-y-1.5">
                              <div className="font-semibold text-[var(--ink)] tnum">
                                {studioTurnMeta.repeat.status_label} ({studioTurnMeta.repeat.similarity_percent}%)
                              </div>
                              <div>Heard: &ldquo;{studioTurnMeta.repeat.recognized_transcript || "(silence)"}&rdquo;</div>
                              <div className="text-[var(--ink-soft)]">{studioTurnMeta.repeat.feedback}</div>
                            </div>
                          )}
                        </div>
                      ) : (
                        <div className="space-y-4">
                          <div className="max-h-64 overflow-y-auto space-y-2.5 pr-1">
                            {(studioSession.messages || []).map((m, i) => (
                              <div
                                key={i}
                                className={`p-3 rounded-none text-xs whitespace-pre-line max-w-[85%] ${
                                  m.role === "user"
                                    ? "ml-auto bg-[var(--ink)] text-white"
                                    : "bg-[var(--paper)] border border-[var(--line)] text-[var(--ink)]"
                                }`}
                              >
                                {m.content}
                              </div>
                            ))}
                          </div>

                          {studioTurnMeta?.conversation && (studioTurnMeta.conversation.correction || studioTurnMeta.conversation.hint) && (
                            <div className="p-3 rounded-none bg-[var(--accent-soft)] border border-[var(--line)] text-xs space-y-1">
                              {studioTurnMeta.conversation.correction && (
                                <div><strong>Gentle tip:</strong> {studioTurnMeta.conversation.correction}</div>
                              )}
                              {studioTurnMeta.conversation.explanation && (
                                <div className="text-[var(--ink-soft)]">{studioTurnMeta.conversation.explanation}</div>
                              )}
                              {studioTurnMeta.conversation.hint && (
                                <div><strong>Try saying:</strong> {studioTurnMeta.conversation.hint}</div>
                              )}
                            </div>
                          )}

                          <div className="flex flex-wrap gap-2">
                            <input
                              value={studioInput}
                              onChange={(e) => setStudioInput(e.target.value)}
                              disabled={studioBusy}
                              placeholder="Type your reply or record voice..."
                              className="flex-1 min-w-[200px] h-9 rounded-none border border-[var(--line)] px-3 text-xs bg-[var(--paper-raised)] focus:outline-none focus:border-[var(--ink)]"
                            />
                            <Button size="sm" variant="brand" disabled={!studioInput.trim() || studioBusy} onClick={() => sendStudioTurn()}>
                              <Send className="w-3.5 h-3.5" /> Send
                            </Button>
                            <Button size="sm" variant={recording ? "destructive" : "secondary"} disabled={studioBusy} onClick={toggleRecording}>
                              {recording ? <><Square className="w-3.5 h-3.5" /> Stop</> : <><Mic className="w-3.5 h-3.5" /> Voice</>}
                            </Button>
                            <Button size="sm" variant="secondary" disabled={studioBusy} onClick={() => sendStudioTurn({ hint: true })}>
                              Hint
                            </Button>
                            <Button size="sm" variant="primary" disabled={studioBusy || studioSession.turn_count < 1} onClick={assessStudioSession}>
                              Finish &amp; Assess
                            </Button>
                          </div>

                          {studioAssessment && (
                            <div className="p-4 rounded-none bg-[var(--paper)] border border-[var(--ink)] space-y-2.5 text-xs">
                              <div className="flex items-center justify-between">
                                <span className="font-semibold text-sm text-[var(--ink)] tnum">
                                  Assessment Score: {studioAssessment.score}/100
                                </span>
                                <Badge tone={studioAssessment.passed ? "success" : "warning"}>
                                  {studioAssessment.passed ? "Passed" : `Target ${studioAssessment.threshold}`}
                                </Badge>
                              </div>
                              <div className="flex flex-wrap gap-1.5">
                                {Object.entries(studioAssessment.breakdown || {}).map(([k, v]) => (
                                  <Badge key={k} tone="neutral" className="tnum">{k.replace(/_/g, " ")}: {v}</Badge>
                                ))}
                              </div>
                              <p className="text-[var(--ink)]">{studioAssessment.summary}</p>
                              {studioAssessment.corrected_sentences?.length > 0 && (
                                <div className="text-[var(--signal)]">
                                  Suggested phrasing: {studioAssessment.corrected_sentences.join(" · ")}
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      )}
                    </>
                  )}
                </div>
              </div>
            )}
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

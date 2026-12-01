"use client";

import { useEffect, useRef, useState } from "react";
import { useA11y } from "./components/AccessibilityProvider";
import AuthGate from "./components/AuthGate";
import { SUPPORTED_LANGUAGES, getLocalizedNodeName, getUiText } from "../lib/i18n";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

const LANG_LABELS = {
  python: "Python 3.14",
  java: "Java 25",
  cpp: "C++20 (g++ 15)",
  c: "C (gcc 15)",
};

function authHeaders(session, extra = {}) {
  const h = { ...extra };
  if (session?.user_id && session?.user_sha_key) {
    h["X-User-Id"] = session.user_id;
    h["X-User-Sha-Key"] = session.user_sha_key;
  }
  return h;
}

function normalizeOptions(options) {
  if (Array.isArray(options)) return options;
  if (options && typeof options === "object") {
    return Object.entries(options).map(([key, text]) => ({ key, text }));
  }
  return [];
}

export default function Home() {
  const { announce } = useA11y();
  const [activeTab, setActiveTab] = useState("dashboard");
  const [learnFocusNode, setLearnFocusNode] = useState("");
  const [uiLang, setUiLang] = useState("en");
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");
  const [session, setSession] = useState(null);

  const t = getUiText(uiLang);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("vidwan_ui_lang");
      if (saved && ["en", "hi", "kn"].includes(saved)) setUiLang(saved);
    } catch {}
    fetch(`${API_BASE}/api/health`)
      .then((r) => r.json())
      .then((d) => setHealth(d))
      .catch((e) => setHealthError(e.message || "Backend unreachable"));
  }, []);

  const changeUiLang = (code) => {
    setUiLang(code);
    try {
      window.localStorage.setItem("vidwan_ui_lang", code);
    } catch {}
    const lbl = SUPPORTED_LANGUAGES.find((l) => l.code === code)?.label || code;
    announce(`Interface language switched to ${lbl}.`);
  };

  const switchTab = (key, label, focusNode = "") => {
    if (focusNode) setLearnFocusNode(focusNode);
    setActiveTab(key);
    announce(`Switched to ${label} tab.`);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-20">
        <div className="mx-auto max-w-6xl px-4 py-3 space-y-3">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-lg font-semibold tracking-tight text-white">
                {t.appTitle}
              </h1>
              <p className="text-xs text-slate-400">
                {health ? (
                  <span>
                    Neon Connected · Sandbox: <strong className="text-emerald-400">{health.sandbox_provider}</strong> · LLM:{" "}
                    <strong className={health.llm?.reachable ? "text-emerald-400" : "text-amber-300"}>
                      {health.llm?.model_name} ({health.llm?.reachable ? "online" : "fallback mode"})
                    </strong>{" "}
                    · {health.counts?.placement_lessons ?? 44} Lessons · {health.counts?.questions} Apt ·{" "}
                    {health.counts?.cs_fundamentals_questions} CS · {health.counts?.coding_problems} Coding
                  </span>
                ) : healthError ? (
                  <span className="text-rose-400">Backend offline ({healthError}) — start FastAPI on :8000</span>
                ) : (
                  "Connecting to backend..."
                )}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <div className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1" role="group" aria-label={t.languageLabel}>
                <span className="text-[11px] text-slate-400 mr-1">{t.languageLabel}:</span>
                {SUPPORTED_LANGUAGES.map((l) => (
                  <button
                    key={l.code}
                    type="button"
                    aria-pressed={uiLang === l.code}
                    onClick={() => changeUiLang(l.code)}
                    className={`rounded px-2 py-0.5 text-[11px] font-medium transition ${
                      uiLang === l.code ? "bg-emerald-600 text-white" : "text-slate-300 hover:bg-slate-800"
                    }`}
                  >
                    {l.label}
                  </button>
                ))}
              </div>
              <nav role="tablist" aria-label="Coaching Modules" className="flex flex-wrap gap-1.5">
                {[
                  ["dashboard", t.tabs.dashboard],
                  ["learn", t.tabs.learn],
                  ["coding", t.tabs.coding],
                  ["aptitude", t.tabs.aptitude],
                  ["cs", t.tabs.cs],
                  ["interview", t.tabs.interview],
                  ["resume", t.tabs.resume],
                  ["english", t.tabs.english],
                ].map(([key, label]) => (
                  <button
                    key={key}
                    role="tab"
                    aria-selected={activeTab === key}
                    onClick={() => switchTab(key, label)}
                    className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                      activeTab === key
                        ? "bg-indigo-500 text-white shadow"
                        : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </nav>
            </div>
          </div>

          <AuthGate session={session} onSessionChange={setSession} />
        </div>
      </header>

      <main id="main-content" tabIndex={-1} className="mx-auto max-w-6xl px-4 py-6">
        {activeTab === "dashboard" && <DashboardTab session={session} onNavigate={switchTab} t={t} />}
        {activeTab === "learn" && (
          <LearnHubTab
            session={session}
            uiLang={uiLang}
            t={t}
            focusNode={learnFocusNode}
            onNavigate={switchTab}
          />
        )}
        {activeTab === "coding" && <CodingTab session={session} />}
        {activeTab === "aptitude" && <McqPracticePanel mode="aptitude" session={session} />}
        {activeTab === "cs" && <McqPracticePanel mode="cs_fundamentals" session={session} />}
        {activeTab === "interview" && <InterviewTab session={session} />}
        {activeTab === "resume" && <ResumeTab session={session} />}
        {activeTab === "english" && <EnglishTab />}
      </main>
    </div>
  );
}

/* ========================================================================= */
/* 0. READINESS SCORE & DAILY PLAN DASHBOARD (E5 + E6 + E8)                  */
/* ========================================================================= */
function DashboardTab({ session, onNavigate, t }) {
  const { announce } = useA11y();
  const [readiness, setReadiness] = useState(null);
  const [plan, setPlan] = useState(null);
  const [dailyMins, setDailyMins] = useState(60);
  const [err, setErr] = useState("");

  const loadAll = async (mins = dailyMins) => {
    if (!session?.authorized && !(session?.user_id && session?.user_sha_key)) return;
    setErr("");
    try {
      const [rResp, pResp] = await Promise.all([
        fetch(`${API_BASE}/api/dashboard/readiness`, { headers: authHeaders(session) }),
        fetch(`${API_BASE}/api/plan/today?daily_minutes=${mins}`, { headers: authHeaders(session) }),
      ]);
      const rData = await rResp.json();
      const pData = await pResp.json();
      if (!rResp.ok) throw new Error(rData.detail || "Failed to load readiness");
      if (!pResp.ok) throw new Error(pData.detail || "Failed to load daily plan");
      setReadiness(rData);
      setPlan(pData);
    } catch (e) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    if (session?.user_id && session?.user_sha_key) loadAll(dailyMins);
  }, [session?.user_id, session?.user_sha_key, session?.authorized]);

  const setItemStatus = async (itemId, status) => {
    const resp = await fetch(`${API_BASE}/api/plan/item/${itemId}/status`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify({ status }),
    });
    if (resp.ok) {
      announce(`Marked plan task ${status}`);
      loadAll(dailyMins);
    }
  };

  if (!(session?.user_id && session?.user_sha_key)) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-300 space-y-2">
        <h2 className="text-base font-semibold text-white">{t.dashboard.heading}</h2>
        <p className="text-xs text-slate-400">{t.dashboard.signInHint}</p>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {err && <div className="rounded-lg border border-rose-800 bg-rose-950/60 p-3 text-xs text-rose-200">{err}</div>}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6 rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">{t.dashboard.readinessTitle}</h2>
            <button onClick={() => loadAll(dailyMins)} className="rounded bg-slate-800 hover:bg-slate-700 px-2.5 py-1 text-xs">
              {t.dashboard.refresh}
            </button>
          </div>
          {readiness ? (
            <>
              <div className="flex items-baseline gap-3">
                <span className="text-3xl font-bold text-emerald-400">{readiness.readiness_score}%</span>
                <span className="text-xs text-slate-400">{readiness.explanation}</span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
                {Object.entries(readiness.components || {}).map(([k, v]) => (
                  <div key={k} className="rounded-lg bg-slate-950 border border-slate-800 p-2.5">
                    <div className="text-slate-400 capitalize">{k.replace("_", " ")}</div>
                    <div className="text-base font-semibold text-white">{v}%</div>
                  </div>
                ))}
              </div>
              <div className="space-y-1.5 pt-2">
                <div className="text-xs font-medium text-slate-400">Topic Mastery & Confidence:</div>
                {Object.keys(readiness.node_mastery || {}).length === 0 ? (
                  <p className="text-xs text-slate-500">Complete an Aptitude, CS MCQ, or Coding session to populate node mastery.</p>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-xs">
                    {Object.entries(readiness.node_mastery).map(([nid, m]) => (
                      <div key={nid} className="flex items-center justify-between rounded bg-slate-950 px-2.5 py-1.5">
                        <span className="text-slate-200">{nid}</span>
                        <span>
                          <strong className="text-indigo-300">{m.mastery}%</strong>{" "}
                          <span className="text-[10px] text-slate-400">({m.confidence} · {m.attempts})</span>
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          ) : (
            <p className="text-xs text-slate-400">Loading readiness telemetry...</p>
          )}
        </div>

        <div className="lg:col-span-6 rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-white">{t.dashboard.planTitle}</h2>
            <div className="flex items-center gap-1.5 text-xs">
              {[30, 60, 120].map((m) => (
                <button
                  key={m}
                  onClick={() => { setDailyMins(m); loadAll(m); }}
                  className={`rounded px-2 py-1 ${dailyMins === m ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300"}`}
                >
                  {m}m
                </button>
              ))}
            </div>
          </div>
          {plan?.items?.length ? (
            <div className="space-y-2 text-xs">
              {plan.items.map((it) => (
                <div key={it.id} className="rounded-lg border border-slate-800 bg-slate-950 p-3 flex items-center justify-between gap-3">
                  <div>
                    <div className="font-semibold text-white">
                      {it.activity_type.replaceAll("_", " ")} {it.node_id ? `(${it.node_id})` : ""} · {it.estimated_minutes} min
                    </div>
                    <div className="text-slate-400">{it.reason}</div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    {it.status === "completed" ? (
                      <span className="rounded bg-emerald-900/60 text-emerald-300 px-2 py-1">{t.dashboard.completed}</span>
                    ) : (
                      <>
                        {it.node_id && (
                          <button
                            onClick={() => onNavigate("learn", t.tabs.learn, it.node_id)}
                            className="rounded bg-sky-700 hover:bg-sky-600 px-2 py-1 text-white"
                          >
                            {t.tabs.learn}
                          </button>
                        )}
                        <button
                          onClick={() => setItemStatus(it.id, "completed")}
                          className="rounded bg-emerald-700 hover:bg-emerald-600 px-2 py-1 text-white"
                        >
                          {t.dashboard.done}
                        </button>
                        <button
                          onClick={() =>
                            onNavigate(
                              it.activity_type.includes("cs_")
                                ? "cs"
                                : it.activity_type.includes("coding")
                                ? "coding"
                                : it.activity_type.includes("interview")
                                ? "interview"
                                : "aptitude",
                              it.activity_type
                            )
                          }
                          className="rounded bg-indigo-700 hover:bg-indigo-600 px-2 py-1 text-white"
                        >
                          {t.dashboard.open}
                        </button>
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-400">Loading study plan...</p>
          )}
        </div>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* 0B. PACK 1 INTERACTIVE LEARNING HUB (W3SCHOOLS-STYLE LESSONS + SANDBOX)   */
/* ========================================================================= */
function LearnHubTab({ session, uiLang, t, focusNode, onNavigate }) {
  const { speak, announce } = useA11y();
  const [nodes, setNodes] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [activeNode, setActiveNode] = useState("");
  const [activeLessonId, setActiveLessonId] = useState("");
  const [catFilter, setCatFilter] = useState("all");
  const [searchTerm, setSearchTerm] = useState("");

  const [tryLang, setTryLang] = useState("python");
  const [tryCode, setTryCode] = useState("");
  const [tryStdin, setTryStdin] = useState("");
  const [tryOut, setTryOut] = useState(null);
  const [tryRunning, setTryRunning] = useState(false);

  const [checkChoices, setCheckChoices] = useState({});
  const [checkFeedback, setCheckFeedback] = useState({});
  const [aiQuery, setAiQuery] = useState("");
  const [aiReply, setAiReply] = useState(null);
  const [aiBusy, setAiBusy] = useState(false);

  useEffect(() => {
    fetch(`${API_BASE}/api/learn/lessons`)
      .then((r) => r.json())
      .then((d) => {
        const nodeList = d.nodes || [];
        const lessonList = d.lessons || [];
        setNodes(nodeList);
        setLessons(lessonList);
        const startNode = focusNode || nodeList[0]?.id || "";
        setActiveNode(startNode);
        const firstLesson = lessonList.find((l) => l.node_id === startNode) || lessonList[0];
        if (firstLesson) setActiveLessonId(firstLesson.id);
      });
  }, []);

  useEffect(() => {
    if (focusNode && lessons.length) {
      setActiveNode(focusNode);
      const match = lessons.find((l) => l.node_id === focusNode);
      if (match) setActiveLessonId(match.id);
    }
  }, [focusNode]);

  const filteredNodes = nodes.filter((node) => {
    const matchesCat = catFilter === "all" || node.parent_id === catFilter;
    if (!matchesCat) return false;
    const q = searchTerm.trim().toLowerCase();
    if (!q) return true;
    const nodeName = getLocalizedNodeName(node, uiLang).toLowerCase();
    const hasMatchingLesson = lessons.some(
      (l) => l.node_id === node.id && (l.title.toLowerCase().includes(q) || l.content.toLowerCase().includes(q))
    );
    return nodeName.includes(q) || hasMatchingLesson;
  });

  const nodeLessons = lessons.filter((l) => l.node_id === activeNode);
  const currentLesson = nodeLessons.find((l) => l.id === activeLessonId) || nodeLessons[0];

  useEffect(() => {
    if (!currentLesson) return;
    const ti = currentLesson.try_it_code || {};
    const defLang = ti.default_lang || (ti.python ? "python" : ti.cpp ? "cpp" : "python");
    setTryLang(defLang);
    setTryCode(ti[defLang] || "");
    setTryStdin(ti.stdin || "");
    setTryOut(null);
    setCheckChoices({});
    setCheckFeedback({});
    setAiReply(null);
  }, [currentLesson?.id]);

  const selectNode = (nid) => {
    setActiveNode(nid);
    const first = lessons.find((l) => l.node_id === nid);
    if (first) setActiveLessonId(first.id);
  };

  const switchSnippetLang = (langKey) => {
    setTryLang(langKey);
    setTryCode(currentLesson?.try_it_code?.[langKey] || "");
    setTryOut(null);
  };

  const runTryIt = async () => {
    if (!tryCode.trim()) return;
    setTryRunning(true);
    setTryOut(null);
    try {
      const resp = await fetch(`${API_BASE}/api/coding/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ language: tryLang, code: tryCode, custom_input: tryStdin }),
      });
      const d = await resp.json();
      setTryOut(d);
      announce(`Snippet execution finished: ${d.status}`);
    } finally {
      setTryRunning(false);
    }
  };

  const checkQuickAnswer = async (idx) => {
    const chosen = checkChoices[idx];
    if (!chosen || !currentLesson) return;
    const resp = await fetch(`${API_BASE}/api/learn/check`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lesson_id: currentLesson.id, question_index: idx, chosen_option: chosen }),
    });
    const d = await resp.json();
    setCheckFeedback((p) => ({ ...p, [idx]: d }));
    announce(d.is_correct ? `Correct! ${d.explanation}` : `Incorrect. Correct option: ${d.correct_option}. ${d.explanation}`);
  };

  const askLessonAi = async () => {
    if (!currentLesson || !aiQuery.trim()) return;
    setAiBusy(true);
    try {
      const resp = await fetch(`${API_BASE}/api/learn/ask`, {
        method: "POST",
        headers: authHeaders(session, { "Content-Type": "application/json" }),
        body: JSON.stringify({ lesson_id: currentLesson.id, question: aiQuery, language: uiLang }),
      });
      const d = await resp.json();
      setAiReply(d);
    } finally {
      setAiBusy(false);
    }
  };

  const practiceTarget = (nid) => {
    if (!nid) return "aptitude";
    if (nid.startsWith("cs_")) return "cs";
    if (nid.startsWith("coding_")) return "coding";
    return "aptitude";
  };

  const ti = currentLesson?.try_it_code || {};
  const availableTryLangs = ["python", "cpp", "java", "c"].filter((k) => Boolean(ti[k]));

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-white">{t.learn.heading}</h2>
          <p className="text-xs text-slate-400">{t.learn.subtitle}</p>
        </div>
        {currentLesson && (
          <button
            onClick={() => onNavigate(practiceTarget(currentLesson.node_id), t.tabs[practiceTarget(currentLesson.node_id)])}
            className="rounded-lg bg-emerald-600 hover:bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-white"
          >
            {t.learn.practiseBtn} →
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <aside className="lg:col-span-4 rounded-xl border border-slate-800 bg-slate-900 p-3 space-y-2 h-fit">
          <div className="text-xs font-semibold text-slate-400 px-1">
            {t.learn.topics} ({nodes.length} · {lessons.length} {t.learn.lessonsCount})
          </div>
          <div className="flex flex-wrap gap-1">
            {[
              ["all", "All"],
              ["aptitude", "Aptitude"],
              ["coding", "DSA"],
              ["cs_fundamentals", "CS"],
            ].map(([ck, lbl]) => (
              <button
                key={ck}
                onClick={() => setCatFilter(ck)}
                className={`rounded px-2 py-1 text-[11px] font-medium ${
                  catFilter === ck ? "bg-emerald-600 text-white" : "bg-slate-950 text-slate-300 hover:bg-slate-800"
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>
          <input
            type="search"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Filter lessons..."
            aria-label="Filter Learn Hub topics and lessons"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200"
          />
          {filteredNodes.map((node) => (
            <button
              key={node.id}
              onClick={() => selectNode(node.id)}
              aria-pressed={activeNode === node.id}
              className={`w-full text-left rounded-lg px-3 py-2 text-xs transition flex items-center justify-between ${
                activeNode === node.id
                  ? "bg-indigo-600 text-white font-semibold"
                  : "bg-slate-950 text-slate-300 hover:bg-slate-800"
              }`}
            >
              <span>{getLocalizedNodeName(node, uiLang)}</span>
              <span className="text-[10px] opacity-75">
                {lessons.filter((l) => l.node_id === node.id).length}
              </span>
            </button>
          ))}
        </aside>

        <section className="lg:col-span-8 space-y-4">
          {nodeLessons.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {nodeLessons.map((ls, i) => (
                <button
                  key={ls.id}
                  onClick={() => setActiveLessonId(ls.id)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                    currentLesson?.id === ls.id
                      ? "bg-indigo-500 text-white"
                      : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                  }`}
                >
                  {i + 1}. {ls.title}
                </button>
              ))}
            </div>
          )}

          {currentLesson && (
            <div className="space-y-4">
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-xs">
                    <span className="rounded bg-indigo-500/20 text-indigo-300 px-2 py-0.5">{currentLesson.level}</span>
                    <span className="text-slate-400">
                      {getLocalizedNodeName(
                        { id: currentLesson.node_id, name: currentLesson.node_name, translations: currentLesson.node_translations },
                        uiLang
                      )}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => speak(currentLesson.content.replaceAll("#", ""))}
                    className="rounded bg-sky-700 hover:bg-sky-600 px-2.5 py-1 text-[11px] font-medium text-white"
                  >
                    {t.learn.readAloud}
                  </button>
                </div>
                <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-200">
                  {currentLesson.content}
                </pre>
              </div>

              {availableTryLangs.length > 0 && (
                <div className="rounded-xl border border-emerald-900/60 bg-slate-900 p-4 space-y-3 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <strong className="text-emerald-400 text-sm">{t.learn.tryItHeading}</strong>
                    <div className="flex gap-1.5">
                      {availableTryLangs.map((lk) => (
                        <button
                          key={lk}
                          onClick={() => switchSnippetLang(lk)}
                          className={`rounded px-2.5 py-1 text-xs ${
                            tryLang === lk ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300"
                          }`}
                        >
                          {LANG_LABELS[lk] || lk}
                        </button>
                      ))}
                    </div>
                  </div>
                  <textarea
                    rows={8}
                    spellCheck={false}
                    value={tryCode}
                    onChange={(e) => setTryCode(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-emerald-100"
                  />
                  <div className="grid sm:grid-cols-2 gap-3">
                    <div>
                      <div className="text-slate-400 mb-1">stdin</div>
                      <textarea
                        rows={2}
                        value={tryStdin}
                        onChange={(e) => setTryStdin(e.target.value)}
                        className="w-full rounded border border-slate-700 bg-slate-950 p-2 font-mono text-xs text-slate-200"
                      />
                    </div>
                    <div>
                      <div className="text-slate-400 mb-1">{t.learn.expectedOutput}</div>
                      <pre className="rounded border border-slate-800 bg-slate-950 p-2 font-mono text-xs text-emerald-300 whitespace-pre-wrap">
                        {ti.expected_output || "(run to inspect stdout)"}
                      </pre>
                    </div>
                  </div>
                  <button
                    disabled={tryRunning}
                    onClick={runTryIt}
                    className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-4 py-2 font-semibold text-white"
                  >
                    {tryRunning ? t.learn.running : t.learn.runSnippet}
                  </button>
                  {tryOut && (
                    <div className="rounded-lg bg-slate-950 border border-slate-800 p-3 font-mono space-y-1">
                      <div className="text-sky-300">
                        {tryOut.status} ({tryOut.compiler}) · {tryOut.runtime_ms} ms
                      </div>
                      <div className="text-slate-400">{t.learn.actualOutput}:</div>
                      <pre className="text-emerald-200 whitespace-pre-wrap">{tryOut.stdout || "(empty)"}</pre>
                      {tryOut.stderr && <pre className="text-rose-300 whitespace-pre-wrap">{tryOut.stderr}</pre>}
                    </div>
                  )}
                </div>
              )}

              {currentLesson.check_questions?.length > 0 && (
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3 text-xs">
                  <strong className="text-indigo-300 text-sm block">{t.learn.quickChecks}</strong>
                  {currentLesson.check_questions.map((ck) => {
                    const fb = checkFeedback[ck.index];
                    return (
                      <div key={ck.index} className="rounded-lg bg-slate-950 p-3 space-y-2 border border-slate-800">
                        <p className="text-slate-100 font-medium">
                          {ck.index + 1}. {ck.stem}
                        </p>
                        <div className="grid sm:grid-cols-2 gap-1.5">
                          {Object.entries(ck.options || {}).map(([k, txt]) => (
                            <button
                              key={k}
                              onClick={() => setCheckChoices((p) => ({ ...p, [ck.index]: k }))}
                              className={`text-left rounded border px-2.5 py-1.5 ${
                                checkChoices[ck.index] === k
                                  ? "border-indigo-400 bg-indigo-500/20 text-white"
                                  : "border-slate-800 bg-slate-900 text-slate-300"
                              }`}
                            >
                              <strong>{k}.</strong> {txt}
                            </button>
                          ))}
                        </div>
                        <div className="flex items-center gap-3">
                          <button
                            disabled={!checkChoices[ck.index]}
                            onClick={() => checkQuickAnswer(ck.index)}
                            className="rounded bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 px-3 py-1 text-white"
                          >
                            {t.learn.checkAnswer}
                          </button>
                          {fb && (
                            <span className={fb.is_correct ? "text-emerald-400 font-semibold" : "text-rose-400 font-semibold"}>
                              {fb.is_correct ? "✓ Correct!" : `✕ Answer: ${fb.correct_option}`} — {fb.explanation}
                            </span>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2 text-xs">
                <strong className="text-sky-300">{t.learn.askAiHeading}</strong>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={aiQuery}
                    onChange={(e) => setAiQuery(e.target.value)}
                    placeholder={t.learn.askAiPlaceholder}
                    className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                  />
                  <button
                    disabled={aiBusy || !aiQuery.trim()}
                    onClick={askLessonAi}
                    className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-40 px-4 py-2 font-semibold text-white"
                  >
                    {aiBusy ? "..." : t.learn.askAiBtn}
                  </button>
                </div>
                {aiReply && (
                  <div className="rounded-lg bg-slate-950 border border-slate-800 p-3 text-slate-200 space-y-1">
                    <div className="text-[11px] text-slate-400">
                      {aiReply.source} · {aiReply.model} ({aiReply.language})
                    </div>
                    <p className="whitespace-pre-wrap leading-relaxed">{aiReply.answer}</p>
                  </div>
                )}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* 1. CODING SANDBOX + SOCRATIC COACH TAB                                    */
/* ========================================================================= */
function CodingTab({ session }) {
  const { speak, announce } = useA11y();
  const [problems, setProblems] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState("");
  const [customInput, setCustomInput] = useState("");
  const [useCustom, setUseCustom] = useState(false);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [hintQuestion, setHintQuestion] = useState("");
  const [hintReply, setHintReply] = useState(null);
  const [reviewData, setReviewData] = useState(null);
  const [unlockedSol, setUnlockedSol] = useState(null);
  const [solLang, setSolLang] = useState("python");

  useEffect(() => {
    fetch(`${API_BASE}/api/coding/problems`)
      .then((r) => r.json())
      .then((d) => {
        const list = d.problems || [];
        setProblems(list);
        if (list.length > 0) {
          setSelectedId(list[0].id);
          setCode(list[0].starter_code?.python || "");
          setCustomInput(list[0].sample_tests?.[0]?.input || "");
        }
      })
      .catch((e) => setError(e.message));
  }, []);

  const current = problems.find((p) => p.id === selectedId);

  const handleProblemChange = (newId) => {
    setSelectedId(newId);
    const p = problems.find((x) => x.id === newId);
    if (p) {
      setCode(p.starter_code?.[language] || "");
      setCustomInput(p.sample_tests?.[0]?.input || "");
      setResult(null);
      setHintReply(null);
      setReviewData(null);
      setUnlockedSol(null);
      setError("");
      announce(`Loaded problem: ${p.title}`);
    }
  };

  const handleLangChange = (newLang) => {
    setLanguage(newLang);
    if (current) {
      setCode(current.starter_code?.[newLang] || "");
      setResult(null);
      announce(`Selected language: ${LANG_LABELS[newLang]}`);
    }
  };

  const runCode = async (runType) => {
    if (!current) return;
    setRunning(true);
    setError("");
    setResult(null);
    announce("Executing code in isolated sandbox...");
    try {
      const body = {
        problem_id: current.id,
        language,
        code,
        run_type: runType,
        ...(runType === "custom" ? { custom_input: customInput } : {}),
      };
      const resp = await fetch(`${API_BASE}/api/coding/run`, {
        method: "POST",
        headers: authHeaders(session, { "Content-Type": "application/json" }),
        body: JSON.stringify(body),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Execution failed");
      setResult(data);
      if ("tests_passed" in data) {
        announce(`${data.status}: ${data.tests_passed} of ${data.tests_total} tests passed.`);
      } else {
        announce(`Execution finished: ${data.status}`);
      }
    } catch (e) {
      setError(e.message);
      announce(`Execution error: ${e.message}`);
    } finally {
      setRunning(false);
    }
  };

  const askHint = async (hintLevel) => {
    if (!current || !session?.authorized) {
      setError("Please verify login / SHA-256 above to use the AI Socratic Coach.");
      return;
    }
    setError("");
    const resp = await fetch(`${API_BASE}/api/coding/hint`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify({
        problem_id: current.id,
        language,
        user_code: code,
        message: hintQuestion,
        hint_level: hintLevel,
      }),
    });
    const d = await resp.json();
    if (!resp.ok) return setError(d.detail || "Hint failed");
    setHintReply(d);
    announce(`Hint level ${hintLevel}: ${d.hint}`);
  };

  const requestReview = async () => {
    if (!current || !result || !session?.authorized) return;
    const resp = await fetch(`${API_BASE}/api/coding/review`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify({
        problem_id: current.id,
        language,
        code,
        status: result.status || "Executed",
        tests_passed: result.tests_passed || 0,
        tests_total: result.tests_total || 0,
      }),
    });
    const d = await resp.json();
    if (resp.ok) setReviewData(d);
    else setError(d.detail || "Review failed");
  };

  const unlockSolution = async () => {
    if (!current || !session?.authorized) return;
    const resp = await fetch(`${API_BASE}/api/coding/unlock-solution`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify({ problem_id: current.id }),
    });
    const d = await resp.json();
    if (resp.ok) {
      setUnlockedSol(d.solution_code);
      setSolLang(language);
    }
    else setError(d.detail || "Unlock denied");
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      <div className="lg:col-span-5 space-y-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <label htmlFor="coding-problem-select" className="block text-xs font-medium text-slate-400">
              Select Problem ({problems.length} available)
            </label>
            {current && (
              <button
                type="button"
                onClick={() => speak(`${current.title}. ${current.statement}`)}
                className="rounded bg-sky-700 hover:bg-sky-600 px-2 py-1 text-[11px] font-medium text-white"
              >
                Read Aloud
              </button>
            )}
          </div>
          <select
            id="coding-problem-select"
            value={selectedId}
            onChange={(e) => handleProblemChange(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
          >
            {problems.map((p, idx) => (
              <option key={p.id} value={p.id}>
                {idx + 1}. [{p.difficulty.toUpperCase()}] {p.title} ({p.node_id.replace("coding_", "")})
              </option>
            ))}
          </select>

          {current && (
            <div className="space-y-3 pt-2 text-sm">
              <div className="flex items-center gap-2 text-xs">
                <span className="rounded bg-indigo-500/20 text-indigo-300 px-2 py-0.5">{current.node_id}</span>
                <span className="rounded bg-slate-800 text-slate-300 px-2 py-0.5">{current.difficulty}</span>
              </div>
              <pre className="whitespace-pre-wrap font-sans text-slate-200 leading-relaxed text-sm">
                {current.statement}
              </pre>
              {current.constraints && (
                <div className="rounded-lg bg-slate-950 p-2.5 text-xs text-slate-400">
                  <strong className="text-slate-300">Constraints:</strong>
                  <pre className="whitespace-pre-wrap mt-1 font-mono">{current.constraints}</pre>
                </div>
              )}
              {current.sample_tests?.length > 0 && (
                <div className="space-y-2">
                  <div className="text-xs font-medium text-slate-400">Sample Tests (Hidden tests stay on server):</div>
                  {current.sample_tests.map((t) => (
                    <div key={t.test_order} className="rounded-lg bg-slate-950 p-2 text-xs font-mono grid grid-cols-2 gap-2">
                      <div>
                        <div className="text-slate-500">Input #{t.test_order}</div>
                        <pre className="whitespace-pre-wrap text-slate-200">{t.input}</pre>
                      </div>
                      <div>
                        <div className="text-slate-500">Expected</div>
                        <pre className="whitespace-pre-wrap text-emerald-300">{t.expected_output}</pre>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="lg:col-span-7 space-y-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-1.5" role="group" aria-label="Programming Language">
              {Object.entries(LANG_LABELS).map(([k, lbl]) => (
                <button
                  key={k}
                  onClick={() => handleLangChange(k)}
                  aria-pressed={language === k}
                  className={`rounded-md px-2.5 py-1 text-xs font-medium ${
                    language === k ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                  }`}
                >
                  {lbl}
                </button>
              ))}
            </div>
            <label className="flex items-center gap-1.5 text-xs text-slate-400 cursor-pointer">
              <input
                type="checkbox"
                checked={useCustom}
                onChange={(e) => setUseCustom(e.target.checked)}
                className="accent-indigo-500"
              />
              Custom stdin
            </label>
          </div>

          <textarea
            aria-label="Code editor"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            rows={16}
            spellCheck={false}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-emerald-100 focus:border-indigo-500 focus:outline-none"
          />

          {useCustom && (
            <div>
              <label htmlFor="custom-stdin" className="block text-xs text-slate-400 mb-1">Custom Stdin Input</label>
              <textarea
                id="custom-stdin"
                value={customInput}
                onChange={(e) => setCustomInput(e.target.value)}
                rows={3}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2 font-mono text-xs text-slate-200"
              />
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            {useCustom ? (
              <button
                disabled={running}
                onClick={() => runCode("custom")}
                className="rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white"
              >
                {running ? "Running in Sandbox..." : "Run Custom Input"}
              </button>
            ) : (
              <>
                <button
                  disabled={running}
                  onClick={() => runCode("sample")}
                  className="rounded-lg bg-slate-700 hover:bg-slate-600 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white"
                >
                  {running ? "Running..." : "Run Sample Tests"}
                </button>
                <button
                  disabled={running}
                  onClick={() => runCode("submit")}
                  className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white"
                >
                  {running ? "Grading..." : "Submit (Sample + Hidden)"}
                </button>
              </>
            )}
          </div>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-rose-800 bg-rose-950/60 p-3 text-xs text-rose-200">
            Error: {error}
          </div>
        )}

        {result && (
          <div role="status" aria-live="polite" className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3 text-xs">
            {"tests_passed" in result ? (
              <>
                <div className="flex items-center justify-between">
                  <span
                    className={`font-semibold text-sm ${
                      result.status === "Accepted" ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
                    {result.status === "Accepted" ? "✓ " : "✕ "}
                    {result.status} ({result.tests_passed}/{result.tests_total} tests passed)
                  </span>
                  <span className="text-slate-400">
                    Max {result.max_runtime_ms} ms · {result.max_memory_kb} KB
                  </span>
                </div>
                <div className="space-y-2">
                  {result.results.map((r) => (
                    <div
                      key={r.test_id}
                      className={`rounded-lg border p-2.5 ${
                        r.passed ? "border-emerald-800/60 bg-emerald-950/20" : "border-rose-800/60 bg-rose-950/20"
                      }`}
                    >
                      <div className="flex justify-between font-medium">
                        <span>
                          {r.passed ? "✓" : "✕"} Test #{r.test_order} ({r.kind}) — {r.status}
                        </span>
                        <span className="text-slate-400">
                          {r.runtime_ms} ms · {r.memory_kb} KB
                        </span>
                      </div>
                      {r.kind === "sample" && (
                        <div className="mt-1.5 font-mono text-[11px] text-slate-300 space-y-1">
                          <div>Expected: {r.expected_output}</div>
                          <div>Got: {r.actual_output || "(empty)"}</div>
                          {r.stderr && <div className="text-rose-300">Stderr: {r.stderr}</div>}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <div className="space-y-2 font-mono">
                <div className="text-sky-300 font-semibold">
                  {result.status} ({result.compiler}) · {result.runtime_ms} ms · {result.memory_kb} KB
                </div>
                <div>
                  <span className="text-slate-400">Stdout:</span>
                  <pre className="whitespace-pre-wrap text-emerald-200 mt-1">{result.stdout || "(empty)"}</pre>
                </div>
                {result.stderr && (
                  <div>
                    <span className="text-rose-400">Stderr:</span>
                    <pre className="whitespace-pre-wrap text-rose-200 mt-1">{result.stderr}</pre>
                  </div>
                )}
              </div>
            )}
            <div className="pt-2 border-t border-slate-800 flex flex-wrap gap-2">
              <button
                onClick={requestReview}
                className="rounded-lg bg-indigo-700 hover:bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white"
              >
                AI Complexity & Bug Review
              </button>
              <button
                onClick={unlockSolution}
                className="rounded-lg bg-amber-700 hover:bg-amber-600 px-3 py-1.5 text-xs font-medium text-white"
              >
                Unlock Reference Solution
              </button>
            </div>
          </div>
        )}

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <strong className="text-indigo-300">Socratic AI Coding Coach (No spoilers until solved)</strong>
            <div className="flex gap-1.5">
              {[1, 2, 3].map((lvl) => (
                <button
                  key={lvl}
                  onClick={() => askHint(lvl)}
                  className="rounded bg-indigo-600 hover:bg-indigo-500 px-2.5 py-1 text-[11px] font-medium text-white"
                >
                  Hint L{lvl}
                </button>
              ))}
            </div>
          </div>
          <input
            type="text"
            value={hintQuestion}
            onChange={(e) => setHintQuestion(e.target.value)}
            placeholder="Optional question (e.g. 'Why is my two-pointer loop timing out?')"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200"
          />
          {hintReply && (
            <div className="rounded-lg bg-slate-950 p-3 text-slate-200 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
                <span>
                  Level {hintReply.hint_level} · {hintReply.source} ({hintReply.model})
                  {hintReply.solution_unlockable ? " · Solution unlock available" : ""}
                </span>
                {hintReply.solution_unlockable && !unlockedSol && (
                  <button
                    onClick={unlockSolution}
                    className="rounded bg-amber-600 hover:bg-amber-500 px-2.5 py-1 text-[11px] font-semibold text-white"
                  >
                    Unlock Reference Solution
                  </button>
                )}
              </div>
              <p className="whitespace-pre-wrap leading-relaxed">{hintReply.hint}</p>
            </div>
          )}
          {reviewData && (
            <div className="rounded-lg bg-slate-950 border border-indigo-900/60 p-3 space-y-1">
              <div className="font-semibold text-indigo-300">
                Time: {reviewData.time_complexity} · Space: {reviewData.space_complexity}
              </div>
              <p className="text-slate-300">{reviewData.diagnosis}</p>
              <p className="text-emerald-300">Next step: {reviewData.next_step}</p>
            </div>
          )}
          {unlockedSol && (
            <div className="rounded-lg bg-slate-950 border border-amber-800/60 p-3 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-amber-300 font-semibold">
                  Unlocked Solution ({LANG_LABELS[solLang] || solLang}):
                </div>
                <div className="flex gap-1">
                  {["python", "java", "cpp", "c"].filter((k) => unlockedSol[k]).map((k) => (
                    <button
                      key={k}
                      onClick={() => setSolLang(k)}
                      className={`rounded px-2 py-0.5 text-[10px] font-medium ${
                        solLang === k ? "bg-amber-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                      }`}
                    >
                      {k.toUpperCase()}
                    </button>
                  ))}
                </div>
              </div>
              <pre className="whitespace-pre-wrap font-mono text-[11px] text-emerald-200">
                {unlockedSol[solLang] || unlockedSol.python || JSON.stringify(unlockedSol, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/* ========================================================================= */
/* 2. SHARED MCQ PRACTICE PANEL (APTITUDE 300 + CS FUNDAMENTALS 200)         */
/* ========================================================================= */
const QUIZ_AREAS = {
  aptitude: [
    ["aptitude_quant", "Quantitative Aptitude (100)"],
    ["aptitude_logical", "Logical Reasoning (100)"],
    ["aptitude_verbal", "Verbal Ability (100)"],
  ],
  cs_fundamentals: [
    ["cs_dbms", "DBMS (50)"],
    ["cs_os", "Operating Systems (50)"],
    ["cs_cn", "Computer Networks (50)"],
    ["cs_oop", "OOP (50)"],
  ],
};

function McqPracticePanel({ mode, session }) {
  const { speak, announce } = useA11y();
  const areas = QUIZ_AREAS[mode];
  const [nodeId, setNodeId] = useState(areas[0][0]);
  const [questions, setQuestions] = useState([]);
  const [selectedOpts, setSelectedOpts] = useState({});
  const [feedback, setFeedback] = useState({});
  const [aiExplanations, setAiExplanations] = useState({});
  const [practiceSessionId, setPracticeSessionId] = useState(null);
  const [sessionReport, setSessionReport] = useState(null);

  useEffect(() => {
    const endpoint =
      mode === "aptitude"
        ? `${API_BASE}/api/aptitude/questions?node_id=${nodeId}&limit=15`
        : `${API_BASE}/api/cs/questions?node_id=${nodeId}&limit=15`;
    fetch(endpoint)
      .then((r) => r.json())
      .then((d) => {
        setQuestions(d.questions || []);
        setFeedback({});
        setAiExplanations({});
        setPracticeSessionId(null);
        setSessionReport(null);
      });
  }, [mode, nodeId]);

  const startTimedQuiz = async () => {
    if (!session?.authorized) return;
    const resp = await fetch(`${API_BASE}/api/practice/start`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify({ source: mode, node_id: nodeId, mode: "practice", count: 10 }),
    });
    const d = await resp.json();
    if (resp.ok) {
      setQuestions(d.questions || []);
      setPracticeSessionId(d.session_id);
      setFeedback({});
      setSessionReport(null);
      announce(`Started timed 10-question ${nodeId} session.`);
    }
  };

  const checkAnswer = async (qid) => {
    const chosen = selectedOpts[qid];
    if (!chosen) return;
    if (practiceSessionId && session?.authorized) {
      const resp = await fetch(`${API_BASE}/api/practice/answer`, {
        method: "POST",
        headers: authHeaders(session, { "Content-Type": "application/json" }),
        body: JSON.stringify({
          session_id: practiceSessionId,
          source: mode,
          question_id: qid,
          chosen_option: chosen,
        }),
      });
      const data = await resp.json();
      setFeedback((prev) => ({ ...prev, [qid]: data }));
      announce(data.is_correct ? `Correct! ${data.explanation}` : `Incorrect. Answer ${data.correct_option}. ${data.explanation}`);
      return;
    }

    const url = mode === "aptitude" ? `${API_BASE}/api/aptitude/check` : `${API_BASE}/api/cs/check`;
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question_id: qid, chosen_option: chosen }),
    });
    const data = await resp.json();
    setFeedback((prev) => ({ ...prev, [qid]: data }));
    announce(data.is_correct ? `Correct! ${data.explanation}` : `Incorrect. Answer ${data.correct_option}. ${data.explanation}`);
  };

  const finishTimedQuiz = async () => {
    if (!practiceSessionId || !session?.authorized) return;
    const resp = await fetch(`${API_BASE}/api/practice/finish`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify({ session_id: practiceSessionId, source: mode }),
    });
    const d = await resp.json();
    if (resp.ok) setSessionReport(d);
  };

  const fetchAiExplanation = async (qid) => {
    const resp = await fetch(`${API_BASE}/api/practice/explain`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify({ source: mode, question_id: qid }),
    });
    const d = await resp.json();
    if (resp.ok) setAiExplanations((p) => ({ ...p, [qid]: d }));
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap gap-2" role="group" aria-label="Topic Filter">
          {areas.map(([id, label]) => (
            <button
              key={id}
              onClick={() => {
                setNodeId(id);
                announce(`Loaded ${label}`);
              }}
              aria-pressed={nodeId === id}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                nodeId === id ? "bg-indigo-500 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        {session?.authorized && (
          <div className="flex gap-2">
            <button
              onClick={startTimedQuiz}
              className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-1.5 text-xs font-medium text-white"
            >
              Start Tracked 10-Q Quiz
            </button>
            {practiceSessionId && (
              <button
                onClick={finishTimedQuiz}
                className="rounded-lg bg-emerald-600 hover:bg-emerald-500 px-3 py-1.5 text-xs font-medium text-white"
              >
                Finish & Score
              </button>
            )}
          </div>
        )}
      </div>

      {sessionReport && (
        <div className="rounded-xl border border-emerald-800 bg-emerald-950/30 p-4 text-xs space-y-1">
          <div className="font-semibold text-emerald-300">
            Session Complete: {sessionReport.correct}/{sessionReport.total} ({sessionReport.accuracy_pct}%) · Updated Readiness:{" "}
            {sessionReport.readiness_score}%
          </div>
          <div className="text-slate-300">
            Strong: {sessionReport.strong_areas?.join(", ") || "—"} · Needs focus: {sessionReport.weak_areas?.join(", ") || "—"}
          </div>
        </div>
      )}

      <div className="grid gap-4">
        {questions.map((q, idx) => {
          const fb = feedback[q.id];
          const aiExp = aiExplanations[q.id];
          const opts = normalizeOptions(q.options);
          const speakText = `Question ${idx + 1}. ${q.stem}. Options: ${opts.map((o) => `${o.key}: ${o.text}`).join(". ")}`;
          return (
            <div key={q.id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>
                  Question #{idx + 1} · <span className="uppercase">{q.difficulty}</span>
                  {q.subject ? ` · ${q.subject}` : ""}
                </span>
                <button
                  type="button"
                  onClick={() => speak(speakText)}
                  className="rounded bg-sky-700 hover:bg-sky-600 px-2 py-1 text-[11px] text-white"
                >
                  Read Question Aloud
                </button>
              </div>
              <p className="text-sm text-white whitespace-pre-wrap">{q.stem}</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2" role="radiogroup" aria-label={`Options for question ${idx + 1}`}>
                {opts.map((opt) => {
                  const isPicked = selectedOpts[q.id] === opt.key;
                  return (
                    <button
                      key={opt.key}
                      role="radio"
                      aria-checked={isPicked}
                      onClick={() => setSelectedOpts((p) => ({ ...p, [q.id]: opt.key }))}
                      className={`text-left rounded-lg border px-3 py-2 text-xs transition ${
                        isPicked
                          ? "border-indigo-400 bg-indigo-500/20 text-white"
                          : "border-slate-800 bg-slate-950 text-slate-300 hover:border-slate-700"
                      }`}
                    >
                      <strong>{opt.key}.</strong> {opt.text}
                    </button>
                  );
                })}
              </div>
              <div className="flex flex-wrap items-center gap-3">
                <button
                  disabled={!selectedOpts[q.id]}
                  onClick={() => checkAnswer(q.id)}
                  className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 px-3 py-1.5 text-xs font-medium text-white"
                >
                  Check Answer
                </button>
                {fb && (
                  <>
                    <button
                      onClick={() => fetchAiExplanation(q.id)}
                      className="rounded-lg bg-indigo-700 hover:bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white"
                    >
                      AI Step-by-Step Breakdown
                    </button>
                    <span role="status" className={`text-xs font-semibold ${fb.is_correct ? "text-emerald-400" : "text-rose-400"}`}>
                      {fb.is_correct ? "✓ Correct!" : `✕ Incorrect (Answer: ${fb.correct_option})`}
                    </span>
                  </>
                )}
              </div>
              {fb && (
                <div className="rounded-lg bg-slate-950 p-3 text-xs text-slate-300 whitespace-pre-wrap space-y-2">
                  <div>
                    <strong className="text-indigo-300">Explanation: </strong>
                    {fb.explanation}
                    {fb.mastery && (
                      <span className="ml-2 text-emerald-300">
                        (Mastery: {fb.mastery.mastery}% · {fb.mastery.confidence})
                      </span>
                    )}
                  </div>
                  {aiExp && (
                    <div className="border-t border-slate-800 pt-2 space-y-1">
                      <div className="font-semibold text-sky-300">
                        AI Breakdown ({aiExp._meta?.source}): {aiExp.summary}
                      </div>
                      <ul className="list-disc pl-4 space-y-0.5 text-slate-300">
                        {aiExp.steps?.map((st, i) => (
                          <li key={i}>{st}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* ========================================================================= */
/* 3. TECHNICAL INTERVIEW COACH TAB (LIVE AI MOCK + 8 SUBJECT BANK)          */
/* ========================================================================= */
function InterviewTab({ session }) {
  const { speak, announce } = useA11y();
  const [subjects, setSubjects] = useState([]);
  const [activeSubj, setActiveSubj] = useState("");
  const [questions, setQuestions] = useState([]);
  const [revealed, setRevealed] = useState({});
  const [mockSess, setMockSess] = useState(null);
  const [answerText, setAnswerText] = useState("");
  const [lastTurnEval, setLastTurnEval] = useState(null);
  const [busy, setBusy] = useState(false);
  const [mockErr, setMockErr] = useState("");

  useEffect(() => {
    fetch(`${API_BASE}/api/interview/questions`)
      .then((r) => r.json())
      .then((d) => {
        setSubjects(d.subjects || []);
        if (d.subjects?.length) setActiveSubj(d.subjects[0]);
        setQuestions(d.questions || []);
      });
  }, []);

  const startMock = async () => {
    if (!session?.authorized || !activeSubj) {
      setMockErr("Verify login & SHA-256 above before starting a scored mock interview.");
      return;
    }
    setBusy(true);
    setMockErr("");
    setLastTurnEval(null);
    try {
      const resp = await fetch(`${API_BASE}/api/interview/session/start`, {
        method: "POST",
        headers: authHeaders(session, { "Content-Type": "application/json" }),
        body: JSON.stringify({ subject: activeSubj, num_questions: 5 }),
      });
      const d = await resp.json();
      if (!resp.ok) throw new Error(d.detail || "Could not start mock session");
      setMockSess(d);
      announce(`Started ${activeSubj} interview: ${d.current_question?.question_text}`);
    } catch (e) {
      setMockErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const submitAnswer = async () => {
    if (!mockSess?.session_id || !answerText.trim()) return;
    setBusy(true);
    setMockErr("");
    try {
      const resp = await fetch(`${API_BASE}/api/interview/session/${mockSess.session_id}/answer`, {
        method: "POST",
        headers: authHeaders(session, { "Content-Type": "application/json" }),
        body: JSON.stringify({ learner_text: answerText }),
      });
      const d = await resp.json();
      if (!resp.ok) throw new Error(d.detail || "Answer evaluation failed");
      setLastTurnEval(d.evaluation);
      setMockSess((prev) => ({
        ...prev,
        state: d.state,
        current_index: d.current_index,
        follow_up_used: d.follow_up_used,
        current_question: d.next_question,
        session_report: d.session_report,
      }));
      setAnswerText("");
      announce(`Score ${d.evaluation?.score_0_5}/5. ${d.evaluation?.feedback}`);
    } catch (e) {
      setMockErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const visible = activeSubj ? questions.filter((q) => q.subject === activeSubj) : questions;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Interview Subjects">
          {subjects.map((s) => (
            <button
              key={s}
              onClick={() => {
                setActiveSubj(s);
                announce(`Selected interview subject: ${s}`);
              }}
              aria-pressed={activeSubj === s}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                activeSubj === s ? "bg-indigo-500 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
              }`}
            >
              {s}
            </button>
          ))}
        </div>
        <button
          disabled={busy || !activeSubj}
          onClick={startMock}
          className="rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-white"
        >
          Start 5-Q Live Mock ({activeSubj || "..."})
        </button>
      </div>

      {mockErr && <div className="rounded-lg border border-rose-800 bg-rose-950/60 p-3 text-xs text-rose-200">{mockErr}</div>}

      {mockSess && (
        <div className="rounded-xl border border-indigo-800 bg-slate-900 p-4 space-y-3 text-xs">
          <div className="flex items-center justify-between">
            <strong className="text-indigo-300">
              Live Interview ({mockSess.subject}) ·{" "}
              {mockSess.state === "completed"
                ? "Completed"
                : `Question ${mockSess.current_index + 1}/${mockSess.total_questions}${
                    mockSess.current_question?.is_followup ? " (Follow-up)" : ""
                  }`}
            </strong>
            {mockSess.current_question && (
              <button
                onClick={() => speak(mockSess.current_question.question_text)}
                className="rounded bg-sky-700 hover:bg-sky-600 px-2 py-1 text-[11px] text-white"
              >
                Read Aloud
              </button>
            )}
          </div>

          {mockSess.current_question && (
            <>
              <p className="text-sm text-white font-medium">{mockSess.current_question.question_text}</p>
              <textarea
                rows={4}
                value={answerText}
                onChange={(e) => setAnswerText(e.target.value)}
                placeholder="Type your structured interview answer here..."
                className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2.5 text-xs text-slate-100"
              />
              <button
                disabled={busy || !answerText.trim()}
                onClick={submitAnswer}
                className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 px-4 py-2 text-xs font-semibold text-white"
              >
                {busy ? "Evaluating..." : "Submit Answer for Rubric Grading"}
              </button>
            </>
          )}

          {lastTurnEval && (
            <div className="rounded-lg bg-slate-950 p-3 space-y-1.5 border border-slate-800">
              <div className="font-semibold text-emerald-300">
                Rubric Score: {lastTurnEval.score_0_5}/5 · Feedback: {lastTurnEval.feedback}
              </div>
              <div className="text-slate-300">
                Matched: {lastTurnEval.correct_concepts?.join(", ") || "—"} | Missing:{" "}
                {lastTurnEval.missing_concepts?.join(", ") || "—"}
              </div>
            </div>
          )}

          {mockSess.session_report && (
            <div className="rounded-lg bg-emerald-950/30 border border-emerald-800 p-3 space-y-1">
              <div className="font-semibold text-emerald-300">
                Final Session Report (Avg {mockSess.session_report.average_score_0_5}/5)
              </div>
              <p className="text-slate-200">{mockSess.session_report.summary}</p>
              <p className="text-slate-400">
                Strengths: {mockSess.session_report.strengths?.join(", ") || "—"} · Revision topics:{" "}
                {mockSess.session_report.gaps?.join(", ") || "—"}
              </p>
            </div>
          )}
        </div>
      )}

      <div className="grid gap-4">
        {visible.map((q, idx) => (
          <div key={q.id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>
                {q.subject} · Q{idx + 1} · <span className="uppercase">{q.difficulty}</span>
              </span>
              <button
                type="button"
                onClick={() => speak(`${q.subject} question ${idx + 1}. ${q.question_text}`)}
                className="rounded bg-sky-700 hover:bg-sky-600 px-2 py-1 text-[11px] text-white"
              >
                Read Aloud
              </button>
            </div>
            <p className="text-sm font-medium text-white">{q.question_text}</p>
            <button
              aria-expanded={!!revealed[q.id]}
              onClick={() => setRevealed((p) => ({ ...p, [q.id]: !p[q.id] }))}
              className="rounded-lg bg-slate-800 hover:bg-slate-700 px-3 py-1.5 text-xs text-indigo-300"
            >
              {revealed[q.id] ? "Hide Key Points & Rubric" : "Show Key Points & 0-5 Rubric"}
            </button>

            {revealed[q.id] && (
              <div className="grid sm:grid-cols-3 gap-3 rounded-lg bg-slate-950 p-3 text-xs">
                <div>
                  <strong className="text-emerald-400 block mb-1">Key Points</strong>
                  <ul className="list-disc pl-4 space-y-1 text-slate-300">
                    {q.key_points?.map((kp, i) => (
                      <li key={i}>{kp}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <strong className="text-amber-400 block mb-1">Common Mistakes</strong>
                  <ul className="list-disc pl-4 space-y-1 text-slate-300">
                    {q.common_mistakes?.map((cm, i) => (
                      <li key={i}>{cm}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <strong className="text-indigo-300 block mb-1">0–5 Evaluation Rubric</strong>
                  <div className="space-y-1 text-slate-300">
                    {Object.entries(q.rubric || {}).map(([k, v]) => (
                      <div key={k}>
                        <span className="capitalize font-semibold text-slate-200">{k}:</span> {v}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

/* ========================================================================= */
/* 3B. P1-D RESUME REVIEW TAB (PDF UPLOAD + ATS + AI CRITIQUE)               */
/* ========================================================================= */
function ResumeTab({ session }) {
  const { announce } = useA11y();
  const [file, setFile] = useState(null);
  const [jd, setJd] = useState("");
  const [uploading, setUploading] = useState(false);
  const [reviewRes, setReviewRes] = useState(null);
  const [err, setErr] = useState("");

  const handleAnalyze = async () => {
    if (!session?.authorized) return setErr("Please verify login & SHA-256 above before uploading a resume.");
    if (!file) return setErr("Please select a text-selectable PDF resume.");
    setUploading(true);
    setErr("");
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("job_description", jd);
      const resp = await fetch(`${API_BASE}/api/resume/review`, {
        method: "POST",
        headers: authHeaders(session),
        body: fd,
      });
      const d = await resp.json();
      if (!resp.ok) throw new Error(d.detail || "Resume analysis failed");
      setReviewRes(d);
      announce("Resume analysis complete.");
    } catch (e) {
      setErr(e.message);
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async () => {
    if (!reviewRes?.document_id || !session?.authorized) return;
    const resp = await fetch(`${API_BASE}/api/resume/${reviewRes.document_id}`, {
      method: "DELETE",
      headers: authHeaders(session),
    });
    if (resp.ok) {
      setReviewRes(null);
      announce("Resume deleted from private storage.");
    }
  };

  const a = reviewRes?.analysis;
  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3 text-xs">
        <h2 className="text-sm font-semibold text-white">P1-D Placement Resume Review (Private PDF + JD Match)</h2>
        <div className="grid sm:grid-cols-2 gap-3">
          <div>
            <label htmlFor="resume-pdf-input" className="block text-slate-400 mb-1">
              Upload Resume PDF (max 5 MB)
            </label>
            <input
              id="resume-pdf-input"
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2 text-xs text-slate-200"
            />
          </div>
          <div>
            <label htmlFor="resume-jd-input" className="block text-slate-400 mb-1">
              Optional Target Job Description (JD)
            </label>
            <textarea
              id="resume-jd-input"
              rows={3}
              value={jd}
              onChange={(e) => setJd(e.target.value)}
              placeholder="Paste target SDE / Data / Backend JD keywords..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2 text-xs text-slate-200"
            />
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            disabled={uploading}
            onClick={handleAnalyze}
            className="rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white"
          >
            {uploading ? "Analyzing PDF..." : "Upload & Analyze Resume"}
          </button>
          {reviewRes?.download_url && (
            <a
              href={`${API_BASE}${reviewRes.download_url}`}
              target="_blank"
              rel="noreferrer"
              className="rounded-lg bg-slate-800 hover:bg-slate-700 px-3 py-2 text-xs text-sky-300"
            >
              Download Saved PDF (Signed URL)
            </a>
          )}
          {reviewRes?.document_id && (
            <button
              onClick={handleDelete}
              className="rounded-lg bg-rose-800 hover:bg-rose-700 px-3 py-2 text-xs text-white"
            >
              Delete Resume
            </button>
          )}
        </div>
        {err && <div className="rounded bg-rose-950/60 border border-rose-800 p-2.5 text-rose-200">{err}</div>}
      </div>

      {a && (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3 text-xs">
          <div className="font-semibold text-emerald-300">{a.summary}</div>
          <div className="grid sm:grid-cols-3 gap-3">
            <div className="rounded-lg bg-slate-950 p-3">
              <strong className="text-indigo-300 block mb-1">ATS Telemetry</strong>
              <p>Pages: {a.ats_checks?.page_count} · Words: {a.ats_checks?.word_count}</p>
              <p>Quantified metrics: {a.ats_checks?.quantified_metrics_count}</p>
              {a.ats_checks?.jd_alignment_pct !== null && a.ats_checks?.jd_alignment_pct !== undefined && (
                <p className="text-emerald-300 font-semibold mt-1">JD Keyword Match: {a.ats_checks.jd_alignment_pct}%</p>
              )}
              {a.ats_checks?.jd_missing_keywords?.length > 0 && (
                <p className="text-amber-300 mt-1">Missing JD: {a.ats_checks.jd_missing_keywords.join(", ")}</p>
              )}
            </div>
            <div className="rounded-lg bg-slate-950 p-3">
              <strong className="text-emerald-400 block mb-1">Strengths & Skills</strong>
              <p className="text-slate-300 mb-1">Skills: {(a.extracted_skills || []).join(", ") || "—"}</p>
              <ul className="list-disc pl-4 space-y-0.5 text-slate-300">
                {(a.strengths || []).map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>
            <div className="rounded-lg bg-slate-950 p-3">
              <strong className="text-amber-300 block mb-1">Priority Fixes</strong>
              <ul className="list-disc pl-4 space-y-0.5 text-slate-300">
                {(a.priority_fixes || []).map((f, i) => <li key={i}>{f}</li>)}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/* ========================================================================= */
/* 4. ADULT ENGLISH PACK + PROFICIENCY CHECK + MULTI-VOICE TTS + STT MIC     */
/* ========================================================================= */
function EnglishTab() {
  const { speak, announce, captionsEnabled } = useA11y();
  const [data, setData] = useState(null);
  const [subTab, setSubTab] = useState("proficiency");
  const [profAnswers, setProfAnswers] = useState({});
  const [profResult, setProfResult] = useState(null);

  const [voiceId, setVoiceId] = useState("indian_female");
  const [ttsText, setTtsText] = useState("Could you please explain that one more time slowly?");
  const [ttsLoading, setTtsLoading] = useState(false);
  const [audioUrl, setAudioUrl] = useState("");
  const audioRef = useRef(null);

  const [expectedPhrase, setExpectedPhrase] = useState("Good morning, how is my child doing in class?");
  const [transcript, setTranscript] = useState("");
  const [listeningMic, setListeningMic] = useState(false);
  const [speakFeedback, setSpeakFeedback] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/english/overview`)
      .then((r) => r.json())
      .then((d) => setData(d));
  }, []);

  const gradeProficiency = async () => {
    const resp = await fetch(`${API_BASE}/api/english/proficiency/grade`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers: profAnswers }),
    });
    const res = await resp.json();
    setProfResult(res);
    announce(`Assigned CEFR Level ${res.cefr_level} with score ${res.score} out of ${res.total}.`);
  };

  const playTTS = async (textToSpeak) => {
    setTtsLoading(true);
    announce(`Reciting caption: ${textToSpeak}`);
    try {
      const resp = await fetch(`${API_BASE}/api/english/tts`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: textToSpeak, voice_id: voiceId }),
      });
      const res = await resp.json();
      const fullUrl = `${API_BASE}${res.audio_url}`;
      setAudioUrl(fullUrl);
      setTimeout(() => audioRef.current?.play().catch(() => {}), 50);
    } finally {
      setTtsLoading(false);
    }
  };

  const startSTT = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      announce("Browser speech recognition unavailable. Please type your phrase in the transcript box.");
      return;
    }
    const rec = new SpeechRec();
    rec.lang = "en-IN";
    rec.interimResults = false;
    setListeningMic(true);
    announce("Microphone listening... Please speak now.");
    rec.onresult = (ev) => {
      const text = ev.results?.[0]?.[0]?.transcript || "";
      setTranscript(text);
      setListeningMic(false);
      announce(`Heard: ${text}`);
    };
    rec.onerror = () => setListeningMic(false);
    rec.onend = () => setListeningMic(false);
    rec.start();
  };

  const evaluateSpeaking = async () => {
    const resp = await fetch(`${API_BASE}/api/english/speaking/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ expected_text: expectedPhrase, transcribed_text: transcript }),
    });
    const res = await resp.json();
    setSpeakFeedback(res);
    announce(res.feedback);
  };

  if (!data) return <div className="text-sm text-slate-400">Loading English pack...</div>;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-2" role="group" aria-label="English Practice Sections">
        {[
          ["proficiency", `Proficiency Check (${data.proficiency_questions.length})`],
          ["speech", "Multi-Voice TTS & STT Mic"],
          ["vocab", `Vocabulary (${data.vocabulary.length}+)`],
          ["lessons", `Micro-Lessons (${data.lessons.length})`],
          ["listening", `Listening & Role-Play (${data.listening.length})`],
        ].map(([k, lbl]) => (
          <button
            key={k}
            onClick={() => {
              setSubTab(k);
              announce(`Opened ${lbl}`);
            }}
            aria-pressed={subTab === k}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
              subTab === k ? "bg-indigo-500 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            {lbl}
          </button>
        ))}
      </div>

      {subTab === "proficiency" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 flex flex-wrap items-center justify-between gap-3">
            <div className="text-xs text-slate-300">
              Answer any or all of the 20 CEFR questions below and click <strong>Evaluate Level</strong> to get A1 / A2 / B1 placement.
            </div>
            <button
              disabled={Object.keys(profAnswers).length === 0}
              onClick={gradeProficiency}
              className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 px-4 py-2 text-xs font-semibold text-white"
            >
              Evaluate Level ({Object.keys(profAnswers).length} answered)
            </button>
          </div>

          {profResult && (
            <div role="status" className="rounded-xl border border-emerald-700 bg-emerald-950/40 p-4 text-sm">
              <strong className="text-emerald-300">✓ Assigned CEFR Level: {profResult.cefr_level}</strong> · Score:{" "}
              {profResult.score}/{profResult.total}
            </div>
          )}

          {data.proficiency_questions.map((q, idx) => (
            <div key={q.id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>Proficiency Q{idx + 1} · CEFR {q.level}</span>
                <button
                  type="button"
                  onClick={() =>
                    speak(`Proficiency question ${idx + 1}. ${q.stem}. ${q.options.map((o) => `${o.key}: ${o.text}`).join(". ")}`)
                  }
                  className="rounded bg-sky-700 hover:bg-sky-600 px-2 py-1 text-[11px] text-white"
                >
                  Read Aloud
                </button>
              </div>
              <p className="text-sm text-white">{q.stem}</p>
              <div className="grid sm:grid-cols-2 gap-2" role="radiogroup" aria-label={`Proficiency question ${idx + 1}`}>
                {q.options.map((opt) => (
                  <button
                    key={opt.key}
                    role="radio"
                    aria-checked={profAnswers[q.id] === opt.key}
                    onClick={() => setProfAnswers((p) => ({ ...p, [q.id]: opt.key }))}
                    className={`text-left rounded-lg border px-3 py-2 text-xs ${
                      profAnswers[q.id] === opt.key
                        ? "border-indigo-400 bg-indigo-500/20 text-white"
                        : "border-slate-800 bg-slate-950 text-slate-300"
                    }`}
                  >
                    <strong>{opt.key}.</strong> {opt.text}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {subTab === "speech" && (
        <div className="grid md:grid-cols-2 gap-5">
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
            <h2 className="text-sm font-semibold text-white">Text-to-Speech (Multi-Voice Neural Audio)</h2>
            <select
              aria-label="Select TTS Voice"
              value={voiceId}
              onChange={(e) => setVoiceId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            >
              {Object.entries(data.tts_voices || {}).map(([id, info]) => (
                <option key={id} value={id}>
                  {info.label} ({info.voice})
                </option>
              ))}
            </select>
            <textarea
              aria-label="Text to recite"
              value={ttsText}
              onChange={(e) => setTtsText(e.target.value)}
              rows={3}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2.5 text-xs text-slate-200"
            />
            <button
              disabled={ttsLoading}
              onClick={() => playTTS(ttsText)}
              className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-xs font-semibold text-white"
            >
              {ttsLoading ? "Synthesizing MP3..." : "Recite with Selected Voice"}
            </button>
            {audioUrl && (
              <div className="space-y-1.5">
                <audio ref={audioRef} controls src={audioUrl} className="w-full mt-2" />
                {captionsEnabled && (
                  <div className="rounded bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-[11px] text-amber-200">
                    [Closed Caption]: {ttsText}
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
            <h2 className="text-sm font-semibold text-white">Speech-to-Text (Speaking Practice)</h2>
            <label htmlFor="expected-phrase" className="block text-xs text-slate-400">Target sentence to say aloud:</label>
            <input
              id="expected-phrase"
              value={expectedPhrase}
              onChange={(e) => setExpectedPhrase(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-emerald-200"
            />
            <div className="flex gap-2">
              <button
                onClick={startSTT}
                className={`rounded-lg px-4 py-2 text-xs font-semibold text-white ${
                  listeningMic ? "bg-rose-600 animate-pulse" : "bg-sky-600 hover:bg-sky-500"
                }`}
              >
                {listeningMic ? "● Mic Listening (Visual Indicator)..." : "Start Mic (STT)"}
              </button>
              <button
                disabled={!transcript.trim()}
                onClick={evaluateSpeaking}
                className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 px-4 py-2 text-xs font-semibold text-white"
              >
                Check Pronunciation
              </button>
            </div>
            <textarea
              aria-label="Spoken transcript"
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder="Your spoken speech-to-text transcript will appear here (or type to test)..."
              rows={2}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2.5 text-xs text-slate-200"
            />
            {speakFeedback && (
              <div role="status" className="rounded-lg bg-slate-950 p-3 text-xs space-y-2">
                <div className="text-emerald-300 font-medium">{speakFeedback.feedback}</div>
                <div className="text-slate-400">Key word match: {Math.round(speakFeedback.matched_ratio * 100)}%</div>
                <div className="flex flex-wrap gap-1">
                  {speakFeedback.matched_words?.map((w) => (
                    <span key={w} className="rounded bg-emerald-900/60 text-emerald-200 px-1.5 py-0.5 text-[10px]">
                      ✓ {w}
                    </span>
                  ))}
                  {speakFeedback.missed_words?.map((w) => (
                    <span key={w} className="rounded bg-amber-900/60 text-amber-200 px-1.5 py-0.5 text-[10px]">
                      ○ {w}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {subTab === "vocab" && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <label htmlFor="vocab-voice-select" className="text-slate-400">Recitation Voice:</label>
            <select
              id="vocab-voice-select"
              value={voiceId}
              onChange={(e) => setVoiceId(e.target.value)}
              className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-white"
            >
              {Object.entries(data.tts_voices || {}).map(([id, info]) => (
                <option key={id} value={id}>
                  {info.label}
                </option>
              ))}
            </select>
            {audioUrl && <audio ref={audioRef} controls src={audioUrl} className="h-8 ml-auto" />}
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {data.vocabulary.map((v) => (
              <div key={v.id} className="rounded-xl border border-slate-800 bg-slate-900 p-3 space-y-1.5">
                <div className="flex items-center justify-between">
                  <strong className="text-sm text-white capitalize">{v.word}</strong>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-indigo-300">{v.level}</span>
                </div>
                <p className="text-xs text-slate-300">{v.meanings?.en_definition}</p>
                <p className="text-[11px] text-slate-400 italic">&ldquo;{v.meanings?.en_example}&rdquo;</p>
                <button
                  onClick={() => playTTS(v.meanings?.voice_prompt || v.word)}
                  className="mt-1 rounded bg-indigo-600/80 hover:bg-indigo-500 px-2.5 py-1 text-[11px] text-white"
                >
                  Listen & Show Caption
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {subTab === "lessons" && (
        <div className="grid md:grid-cols-2 gap-4">
          {data.lessons.map((l) => (
            <div key={l.id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
              <div className="flex items-center justify-between text-xs text-indigo-300">
                <span>{l.node_id} · CEFR {l.level}</span>
                <button
                  type="button"
                  onClick={() => speak(l.content)}
                  className="rounded bg-sky-700 hover:bg-sky-600 px-2 py-1 text-[11px] text-white"
                >
                  Read Lesson Aloud
                </button>
              </div>
              <pre className="whitespace-pre-wrap font-sans text-xs text-slate-200 leading-relaxed">{l.content}</pre>
            </div>
          ))}
        </div>
      )}

      {subTab === "listening" && (
        <div className="grid md:grid-cols-2 gap-5">
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-white">Pre-Cached Listening Exercises (With Deaf Captions)</h3>
            {data.listening.map((item, i) => (
              <div key={item.id} className="rounded-xl border border-slate-800 bg-slate-900 p-3 space-y-2 text-xs">
                <div className="flex justify-between text-indigo-300">
                  <span>Clip #{i + 1}</span>
                  <span>CEFR {item.level}</span>
                </div>
                {item.audio_url && (
                  <audio controls src={`${API_BASE}${item.audio_url}`} className="w-full h-9" />
                )}
                {captionsEnabled && (
                  <div className="rounded bg-slate-950 border border-slate-700 p-2 text-amber-200">
                    <strong>[Transcript / Caption]:</strong> {item.transcript}
                  </div>
                )}
              </div>
            ))}
          </div>
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-white">10 Role-Play Scenarios</h3>
            {data.role_plays.map((rp) => (
              <div key={rp.id} className="rounded-xl border border-slate-800 bg-slate-900 p-3 space-y-1 text-xs">
                <div className="flex justify-between">
                  <strong className="text-white">{rp.scenario_title}</strong>
                  <span className="text-emerald-400">{rp.level} · {rp.turn_limit} turns</span>
                </div>
                <p className="text-slate-400">{rp.persona_and_scope_rules}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

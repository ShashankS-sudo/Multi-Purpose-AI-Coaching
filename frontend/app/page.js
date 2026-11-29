"use client";

import { useEffect, useRef, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

const LANG_LABELS = {
  python: "Python 3.14",
  java: "Java 25",
  cpp: "C++20 (g++ 15)",
  c: "C (gcc 15)",
};

export default function Home() {
  const [activeTab, setActiveTab] = useState("coding");
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");

  useEffect(() => {
    fetch(`${API_BASE}/api/health`)
      .then((r) => r.json())
      .then((d) => setHealth(d))
      .catch((e) => setHealthError(e.message || "Backend unreachable"));
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-20">
        <div className="mx-auto max-w-6xl px-4 py-3 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-lg font-semibold tracking-tight text-white">
              Vidhwan Coaching Engine — Live Test Workbench
            </h1>
            <p className="text-xs text-slate-400">
              {health ? (
                <span>
                  Neon Connected · Sandbox: <strong className="text-emerald-400">{health.sandbox_provider}</strong> ·{" "}
                  {health.counts?.questions} Aptitude · {health.counts?.coding_problems} Coding ·{" "}
                  {health.counts?.interview_questions} Interview · {health.counts?.english_questions} English MCQs
                </span>
              ) : healthError ? (
                <span className="text-rose-400">Backend offline ({healthError}) — start FastAPI on :8000</span>
              ) : (
                "Connecting to backend..."
              )}
            </p>
          </div>
          <nav className="flex flex-wrap gap-1.5">
            {[
              ["coding", "Coding Sandbox"],
              ["aptitude", "Aptitude (300)"],
              ["interview", "Interview (8 Sets)"],
              ["english", "English & TTS/STT"],
            ].map(([key, label]) => (
              <button
                key={key}
                onClick={() => setActiveTab(key)}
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
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        {activeTab === "coding" && <CodingTab />}
        {activeTab === "aptitude" && <AptitudeTab />}
        {activeTab === "interview" && <InterviewTab />}
        {activeTab === "english" && <EnglishTab />}
      </main>
    </div>
  );
}

/* ========================================================================= */
/* 1. CODING SANDBOX TAB                                                     */
/* ========================================================================= */
function CodingTab() {
  const [problems, setProblems] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState("");
  const [customInput, setCustomInput] = useState("");
  const [useCustom, setUseCustom] = useState(false);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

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
      setError("");
    }
  };

  const handleLangChange = (newLang) => {
    setLanguage(newLang);
    if (current) {
      setCode(current.starter_code?.[newLang] || "");
      setResult(null);
    }
  };

  const runCode = async (runType) => {
    if (!current) return;
    setRunning(true);
    setError("");
    setResult(null);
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
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Execution failed");
      setResult(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      <div className="lg:col-span-5 space-y-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
          <label className="block text-xs font-medium text-slate-400">
            Select Problem ({problems.length} available)
          </label>
          <select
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
            <div className="flex gap-1.5">
              {Object.entries(LANG_LABELS).map(([k, lbl]) => (
                <button
                  key={k}
                  onClick={() => handleLangChange(k)}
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
            value={code}
            onChange={(e) => setCode(e.target.value)}
            rows={16}
            spellCheck={false}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-emerald-100 focus:border-indigo-500 focus:outline-none"
          />

          {useCustom && (
            <div>
              <label className="block text-xs text-slate-400 mb-1">Custom Stdin Input</label>
              <textarea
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
          <div className="rounded-xl border border-rose-800 bg-rose-950/60 p-3 text-xs text-rose-200">
            Error: {error}
          </div>
        )}

        {result && (
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3 text-xs">
            {"tests_passed" in result ? (
              <>
                <div className="flex items-center justify-between">
                  <span
                    className={`font-semibold text-sm ${
                      result.status === "Accepted" ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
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
                          Test #{r.test_order} ({r.kind}) — {r.status}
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
          </div>
        )}
      </div>
    </div>
  );
}

/* ========================================================================= */
/* 2. APTITUDE QUIZ TAB (300 QUESTIONS)                                      */
/* ========================================================================= */
function AptitudeTab() {
  const [nodeId, setNodeId] = useState("aptitude_quant");
  const [questions, setQuestions] = useState([]);
  const [selectedOpts, setSelectedOpts] = useState({});
  const [feedback, setFeedback] = useState({});

  useEffect(() => {
    fetch(`${API_BASE}/api/aptitude/questions?node_id=${nodeId}&limit=15`)
      .then((r) => r.json())
      .then((d) => {
        setQuestions(d.questions || []);
        setFeedback({});
      });
  }, [nodeId]);

  const checkAnswer = async (qid) => {
    const chosen = selectedOpts[qid];
    if (!chosen) return;
    const resp = await fetch(`${API_BASE}/api/aptitude/check`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question_id: qid, chosen_option: chosen }),
    });
    const data = await resp.json();
    setFeedback((prev) => ({ ...prev, [qid]: data }));
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {[
          ["aptitude_quant", "Quantitative Aptitude (100)"],
          ["aptitude_logical", "Logical Reasoning (100)"],
          ["aptitude_verbal", "Verbal Ability (100)"],
        ].map(([id, label]) => (
          <button
            key={id}
            onClick={() => setNodeId(id)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
              nodeId === id ? "bg-indigo-500 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="grid gap-4">
        {questions.map((q, idx) => {
          const fb = feedback[q.id];
          return (
            <div key={q.id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
              <div className="flex justify-between text-xs text-slate-400">
                <span>Question #{idx + 1}</span>
                <span className="uppercase">{q.difficulty}</span>
              </div>
              <p className="text-sm text-white whitespace-pre-wrap">{q.stem}</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {q.options.map((opt) => {
                  const isPicked = selectedOpts[q.id] === opt.key;
                  return (
                    <button
                      key={opt.key}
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
              <div className="flex items-center gap-3">
                <button
                  disabled={!selectedOpts[q.id]}
                  onClick={() => checkAnswer(q.id)}
                  className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 px-3 py-1.5 text-xs font-medium text-white"
                >
                  Check Answer
                </button>
                {fb && (
                  <span className={`text-xs font-semibold ${fb.is_correct ? "text-emerald-400" : "text-rose-400"}`}>
                    {fb.is_correct ? "Correct!" : `Incorrect (Answer: ${fb.correct_option})`}
                  </span>
                )}
              </div>
              {fb && (
                <div className="rounded-lg bg-slate-950 p-3 text-xs text-slate-300 whitespace-pre-wrap">
                  <strong className="text-indigo-300">Explanation: </strong>
                  {fb.explanation}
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
/* 3. TECHNICAL INTERVIEW TAB (8 SUBJECT SETS)                               */
/* ========================================================================= */
function InterviewTab() {
  const [subjects, setSubjects] = useState([]);
  const [activeSubj, setActiveSubj] = useState("");
  const [questions, setQuestions] = useState([]);
  const [revealed, setRevealed] = useState({});

  useEffect(() => {
    fetch(`${API_BASE}/api/interview/questions`)
      .then((r) => r.json())
      .then((d) => {
        setSubjects(d.subjects || []);
        if (d.subjects?.length) setActiveSubj(d.subjects[0]);
        setQuestions(d.questions || []);
      });
  }, []);

  const visible = activeSubj ? questions.filter((q) => q.subject === activeSubj) : questions;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-1.5">
        {subjects.map((s) => (
          <button
            key={s}
            onClick={() => setActiveSubj(s)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
              activeSubj === s ? "bg-indigo-500 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      <div className="grid gap-4">
        {visible.map((q, idx) => (
          <div key={q.id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
            <div className="flex justify-between text-xs text-slate-400">
              <span>
                {q.subject} · Q{idx + 1}
              </span>
              <span className="uppercase">{q.difficulty}</span>
            </div>
            <p className="text-sm font-medium text-white">{q.question_text}</p>
            <button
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
/* 4. ADULT ENGLISH PACK + PROFICIENCY CHECK + MULTI-VOICE TTS + STT MIC     */
/* ========================================================================= */
function EnglishTab() {
  const [data, setData] = useState(null);
  const [subTab, setSubTab] = useState("proficiency");
  const [profAnswers, setProfAnswers] = useState({});
  const [profResult, setProfResult] = useState(null);

  // TTS & STT state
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
    setProfResult(await resp.json());
  };

  const playTTS = async (textToSpeak) => {
    setTtsLoading(true);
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
      alert("Browser Web Speech API is not supported here—please type your phrase in the box to test evaluation.");
      return;
    }
    const rec = new SpeechRec();
    rec.lang = "en-IN";
    rec.interimResults = false;
    setListeningMic(true);
    rec.onresult = (ev) => {
      const text = ev.results?.[0]?.[0]?.transcript || "";
      setTranscript(text);
      setListeningMic(false);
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
    setSpeakFeedback(await resp.json());
  };

  if (!data) return <div className="text-sm text-slate-400">Loading English pack...</div>;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-2">
        {[
          ["proficiency", `Proficiency Check (${data.proficiency_questions.length})`],
          ["speech", "Multi-Voice TTS & STT Mic"],
          ["vocab", `Vocabulary (${data.vocabulary.length}+)`],
          ["lessons", `Micro-Lessons (${data.lessons.length})`],
          ["listening", `Listening & Role-Play (${data.listening.length})`],
        ].map(([k, lbl]) => (
          <button
            key={k}
            onClick={() => setSubTab(k)}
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
            <div className="rounded-xl border border-emerald-700 bg-emerald-950/40 p-4 text-sm">
              <strong className="text-emerald-300">Assigned CEFR Level: {profResult.cefr_level}</strong> · Score:{" "}
              {profResult.score}/{profResult.total}
            </div>
          )}

          {data.proficiency_questions.map((q, idx) => (
            <div key={q.id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
              <div className="flex justify-between text-xs text-slate-400">
                <span>Proficiency Q{idx + 1}</span>
                <span>CEFR {q.level}</span>
              </div>
              <p className="text-sm text-white">{q.stem}</p>
              <div className="grid sm:grid-cols-2 gap-2">
                {q.options.map((opt) => (
                  <button
                    key={opt.key}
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
            {audioUrl && <audio ref={audioRef} controls src={audioUrl} className="w-full mt-2" />}
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
            <h2 className="text-sm font-semibold text-white">Speech-to-Text (Speaking Practice)</h2>
            <div className="text-xs text-slate-400">Target sentence to say aloud:</div>
            <input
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
                {listeningMic ? "Listening..." : "Start Mic (STT)"}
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
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder="Your spoken speech-to-text transcript will appear here (or type to test)..."
              rows={2}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2.5 text-xs text-slate-200"
            />
            {speakFeedback && (
              <div className="rounded-lg bg-slate-950 p-3 text-xs space-y-1">
                <div className="text-emerald-300 font-medium">{speakFeedback.feedback}</div>
                <div className="text-slate-400">Key word match: {Math.round(speakFeedback.matched_ratio * 100)}%</div>
              </div>
            )}
          </div>
        </div>
      )}

      {subTab === "vocab" && (
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">Recitation Voice:</span>
            <select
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
                  Listen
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
              <div className="flex justify-between text-xs text-indigo-300">
                <span>{l.node_id}</span>
                <span>CEFR {l.level}</span>
              </div>
              <pre className="whitespace-pre-wrap font-sans text-xs text-slate-200 leading-relaxed">{l.content}</pre>
            </div>
          ))}
        </div>
      )}

      {subTab === "listening" && (
        <div className="grid md:grid-cols-2 gap-5">
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-white">Pre-Cached Listening Exercises</h3>
            {data.listening.map((item, i) => (
              <div key={item.id} className="rounded-xl border border-slate-800 bg-slate-900 p-3 space-y-2 text-xs">
                <div className="flex justify-between text-indigo-300">
                  <span>Clip #{i + 1}</span>
                  <span>CEFR {item.level}</span>
                </div>
                {item.audio_url && (
                  <audio controls src={`${API_BASE}${item.audio_url}`} className="w-full h-9" />
                )}
                <p className="text-slate-300">{item.transcript}</p>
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

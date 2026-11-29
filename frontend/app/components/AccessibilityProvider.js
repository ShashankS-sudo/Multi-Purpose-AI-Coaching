"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";

const A11yContext = createContext(null);

export function useA11y() {
  return useContext(A11yContext);
}

export function AccessibilityProvider({ children }) {
  const [highContrast, setHighContrast] = useState(false);
  const [fontScale, setFontScale] = useState("normal"); // normal | lg | xl
  const [screenReaderAuto, setScreenReaderAuto] = useState(false);
  const [captionsEnabled, setCaptionsEnabled] = useState(true);
  const [liveCaption, setLiveCaption] = useState("Ready. Press Alt+R to read page aloud, Alt+S to stop.");
  const [isSpeaking, setIsSpeaking] = useState(false);

  useEffect(() => {
    document.documentElement.setAttribute("data-high-contrast", highContrast ? "true" : "false");
  }, [highContrast]);

  useEffect(() => {
    const sizeMap = { normal: "16px", lg: "19px", xl: "22px" };
    document.documentElement.style.fontSize = sizeMap[fontScale] || "16px";
  }, [fontScale]);

  const stopSpeech = useCallback(() => {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
  }, []);

  const speak = useCallback((text, forceSpeak = true) => {
    if (!text) return;
    setLiveCaption(text);
    if (!forceSpeak && !screenReaderAuto) return;
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = "en-IN";
      utter.rate = 0.95;
      utter.onstart = () => setIsSpeaking(true);
      utter.onend = () => setIsSpeaking(false);
      utter.onerror = () => setIsSpeaking(false);
      window.speechSynthesis.speak(utter);
    }
  }, [screenReaderAuto]);

  const announce = useCallback((text) => {
    setLiveCaption(text);
    if (screenReaderAuto) {
      speak(text, true);
    }
  }, [screenReaderAuto, speak]);

  const readMainContent = useCallback(() => {
    const main = document.getElementById("main-content");
    if (!main) return;
    const text = main.innerText?.replace(/\s+/g, " ").trim().slice(0, 1200);
    if (text) speak(text, true);
  }, [speak]);

  useEffect(() => {
    const onKey = (e) => {
      if (!e.altKey) return;
      const k = e.key.toLowerCase();
      if (k === "r") {
        e.preventDefault();
        readMainContent();
      } else if (k === "s") {
        e.preventDefault();
        stopSpeech();
      } else if (k === "h") {
        e.preventDefault();
        setHighContrast((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [readMainContent, stopSpeech]);

  return (
    <A11yContext.Provider
      value={{
        highContrast,
        setHighContrast,
        fontScale,
        setFontScale,
        screenReaderAuto,
        setScreenReaderAuto,
        captionsEnabled,
        setCaptionsEnabled,
        liveCaption,
        speak,
        announce,
        stopSpeech,
        isSpeaking,
      }}
    >
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-lg focus:bg-yellow-400 focus:px-4 focus:py-2 focus:text-sm focus:font-bold focus:text-black"
      >
        Skip to main content
      </a>

      {/* Global Accessibility Toolbar (Blind + Deaf Support) */}
      <div
        role="region"
        aria-label="Accessibility Controls"
        className="border-b border-slate-800 bg-slate-900 px-4 py-2 text-xs"
      >
        <div className="mx-auto max-w-6xl flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="font-semibold text-amber-300 mr-1">Accessibility:</span>
            <button
              type="button"
              onClick={() => setHighContrast((v) => !v)}
              aria-pressed={highContrast}
              className={`rounded px-2.5 py-1 font-medium ${
                highContrast ? "bg-yellow-400 text-black" : "bg-slate-800 text-slate-200 hover:bg-slate-700"
              }`}
            >
              High Contrast (Alt+H)
            </button>

            <div className="inline-flex rounded overflow-hidden border border-slate-700" role="group" aria-label="Text size">
              {[["normal", "A"], ["lg", "A+"], ["xl", "A++"]].map(([sz, lbl]) => (
                <button
                  key={sz}
                  type="button"
                  onClick={() => setFontScale(sz)}
                  aria-pressed={fontScale === sz}
                  className={`px-2 py-1 font-semibold ${
                    fontScale === sz ? "bg-indigo-500 text-white" : "bg-slate-800 text-slate-300"
                  }`}
                >
                  {lbl}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => setScreenReaderAuto((v) => !v)}
              aria-pressed={screenReaderAuto}
              className={`rounded px-2.5 py-1 font-medium ${
                screenReaderAuto ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-200 hover:bg-slate-700"
              }`}
            >
              Auto-Read: {screenReaderAuto ? "ON" : "OFF"}
            </button>

            <button
              type="button"
              onClick={readMainContent}
              className="rounded bg-sky-700 hover:bg-sky-600 px-2.5 py-1 font-medium text-white"
            >
              Read Page (Alt+R)
            </button>

            {isSpeaking && (
              <button
                type="button"
                onClick={stopSpeech}
                className="rounded bg-rose-600 hover:bg-rose-500 px-2.5 py-1 font-medium text-white"
              >
                Stop Speech (Alt+S)
              </button>
            )}

            <button
              type="button"
              onClick={() => setCaptionsEnabled((v) => !v)}
              aria-pressed={captionsEnabled}
              className={`rounded px-2.5 py-1 font-medium ${
                captionsEnabled ? "bg-purple-600 text-white" : "bg-slate-800 text-slate-200"
              }`}
            >
              Captions (Deaf/HoH): {captionsEnabled ? "ON" : "OFF"}
            </button>
          </div>
        </div>

        {/* Live Visual Caption & Screen-Reader Announcement Strip */}
        {captionsEnabled && (
          <div
            role="status"
            aria-live="polite"
            className="mx-auto max-w-6xl mt-2 rounded-md border border-slate-700 bg-slate-950 px-3 py-1.5 text-[11px] text-amber-200 flex items-center gap-2"
          >
            <span className="rounded bg-purple-700 px-1.5 py-0.5 text-[10px] font-bold text-white uppercase">
              Live Caption
            </span>
            <span className="truncate">{liveCaption}</span>
          </div>
        )}
      </div>

      {children}
    </A11yContext.Provider>
  );
}

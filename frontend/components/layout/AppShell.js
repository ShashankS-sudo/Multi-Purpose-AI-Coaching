"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  LayoutGrid,
  Clock3,
  Zap,
  Compass,
  Code2,
  MessagesSquare,
  FileText,
  Target,
  Sparkles,
  UserCircle2,
  ShieldCheck,
  ChevronDown,
  Search,
  Bell,
  Languages,
  X,
  LogOut,
  WifiOff,
} from "lucide-react";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import LoginGate from "@/components/auth/LoginGate";
import { useApp } from "./AppProvider";
import { RUNNABLE_PACKS, SARVAM_LANGUAGES } from "@/config/packs";
import { apiRequest } from "@/lib/apiRequest";
import { UserAvatar } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

const WORKSPACE_NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutGrid },
  { href: "/learning-plan", label: "Learning plan", icon: Clock3 },
  { href: "/practice", label: "Practice", icon: Zap },
  { href: "/aptitude", label: "Aptitude", icon: Compass },
  { href: "/coding", label: "Coding", icon: Code2 },
  { href: "/interview", label: "Interview", icon: MessagesSquare },
  { href: "/resume", label: "Resume", icon: FileText },
  { href: "/assessment", label: "Assessment", icon: Target },
  { href: "/coach", label: "AI coach", icon: Sparkles, pill: "NEW" },
  { href: "/profile", label: "Profile", icon: UserCircle2 },
  { href: "/admin", label: "Admin", icon: ShieldCheck },
];

const CRUMB_LABELS = {
  "/dashboard": "Dashboard",
  "/learning-plan": "Learning plan",
  "/practice": "Practice",
  "/aptitude": "Aptitude",
  "/coding": "Coding",
  "/interview": "Interview",
  "/resume": "Resume review",
  "/assessment": "Assessment",
  "/coach": "AI coach",
  "/profile": "Profile & settings",
  "/admin": "Platform overview",
};

export default function AppShell({ children }) {
  const pathname = usePathname();
  const router = useRouter();
  const {
    hydrated,
    activePack,
    switchPack,
    user,
    isAuthenticated,
    logoutUser,
    isOffline,
    lowBandwidth,
    regionalLanguage,
    learningMode,
    updateLocalePreference,
    notify,
  } = useApp();

  const [packMenuOpen, setPackMenuOpen] = useState(false);
  const [bridgeOpen, setBridgeOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  const [bridgePhrase, setBridgePhrase] = useState("");
  const [bridgeResult, setBridgeResult] = useState(null);
  const [bridging, setBridging] = useState(false);

  async function handleBridge(e) {
    e.preventDefault();
    if (!bridgePhrase.trim()) return;
    setBridging(true);
    try {
      const res = await apiRequest("/api/english/bridge-phrase", {
        method: "POST",
        body: {
          phrase: bridgePhrase.trim(),
          learning_mode: learningMode,
          language: regionalLanguage,
        },
      });
      setBridgeResult(res);
    } catch {
      notify("Unable to reach Sarvam AI bridge right now.", "error");
    } finally {
      setBridging(false);
    }
  }

  function handleSearch(e) {
    e.preventDefault();
    const q = searchQuery.trim().toLowerCase();
    if (!q) return;
    const match = WORKSPACE_NAV.find((n) => n.label.toLowerCase().includes(q));
    if (match) {
      router.push(match.href);
    } else if (q.includes("resume")) {
      router.push("/resume");
    } else if (q.includes("setting")) {
      router.push("/profile");
    } else {
      router.push("/aptitude");
    }
    setSearchQuery("");
  }

  const crumb = CRUMB_LABELS[pathname] || "Workspace";

  return (
    <div className="min-h-screen bg-[var(--paper)] flex flex-col">
      {/* Unified Fixed Top Translucent Taskbar (replaces left sidebar across all viewports) */}
      <header
        className="fixed top-0 left-0 right-0 z-40 border-b border-[var(--ink)] backdrop-blur-xl backdrop-saturate-150"
        style={{ background: "rgba(241, 245, 249, 0.72)" }}
      >
        {/* Top Utility Strip: Brand, Pack Switcher, Search, Language Bridge, Account */}
        <div className="max-w-[1320px] mx-auto px-3 sm:px-6 h-12 flex items-center justify-between gap-2 sm:gap-3">
          <div className="flex items-center gap-2 sm:gap-3 min-w-0 flex-1">
            <Link href="/" className="focus-ring inline-flex shrink-0" aria-label="Vidhwan Home">
              <span className="sm:hidden inline-flex"><VidhwanLogo size={26} iconOnly /></span>
              <span className="hidden sm:inline-flex"><VidhwanLogo size={25} /></span>
            </Link>

            <span className="h-4 w-px bg-[var(--ink)]/25 shrink-0" />

            {/* Inline Pack Switcher */}
            <div className="relative min-w-0 flex-1 max-w-[155px] sm:max-w-[230px]">
              <button
                type="button"
                onClick={() => setPackMenuOpen((o) => !o)}
                className="w-full flex items-center gap-2 h-8 px-2 sm:px-2.5 rounded-none border border-[var(--ink)] bg-white/80 hover:bg-white transition-colors text-left cursor-pointer overflow-hidden"
              >
                <span
                  className="w-2.5 h-2.5 shrink-0"
                  style={{ background: activePack.accent_color }}
                />
                <span className="text-xs font-semibold text-[var(--ink)] truncate flex-1 min-w-0">
                  {activePack.display_name}
                </span>
                <ChevronDown className="w-3.5 h-3.5 text-[var(--ink)] shrink-0" />
              </button>

              {packMenuOpen && (
                <div className="absolute left-0 mt-1.5 w-60 p-1 bg-white border border-[var(--ink)] shadow-lg z-50 space-y-0.5">
                  {RUNNABLE_PACKS.map((p) => (
                    <button
                      key={p.pack_id}
                      type="button"
                      onClick={() => {
                        switchPack(p.pack_id);
                        setPackMenuOpen(false);
                        notify(`${p.display_name} selected`, "success");
                      }}
                      className="w-full text-left px-2.5 py-2 text-xs text-[var(--ink)] hover:bg-[var(--accent-soft)] flex items-center gap-2.5 cursor-pointer"
                    >
                      <span className="w-2.5 h-2.5 shrink-0" style={{ background: p.accent_color }} />
                      <span className="truncate font-medium">{p.display_name}</span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-1.5 sm:gap-2.5 shrink-0">
            {isAuthenticated && (
              <>
                <form
                  onSubmit={handleSearch}
                  className="hidden md:flex items-center gap-2 h-8 w-44 lg:w-56 px-2.5 rounded-none border border-[var(--line)] bg-white/80 text-[var(--ink-soft)]"
                >
                  <Search className="w-3.5 h-3.5 shrink-0" />
                  <input
                    type="search"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Jump to module..."
                    aria-label="Search"
                    className="w-full text-xs text-[var(--ink)] bg-transparent focus:outline-none"
                  />
                </form>

                {!lowBandwidth && (
                  <button
                    type="button"
                    onClick={() => setBridgeOpen(true)}
                    className="h-8 px-2.5 rounded-none border border-[var(--line)] bg-white/80 hover:border-[var(--ink)] text-xs font-medium text-[var(--ink)] inline-flex items-center gap-1.5 cursor-pointer"
                  >
                    <Languages className="w-3.5 h-3.5 text-[var(--accent)]" />
                    <span className="hidden sm:inline">Language Bridge</span>
                  </button>
                )}

                <div className="relative">
                  <button
                    type="button"
                    onClick={() => setNotifOpen((o) => !o)}
                    aria-label="Notifications"
                    className="w-8 h-8 rounded-none border border-[var(--line)] bg-white/80 hover:border-[var(--ink)] grid place-items-center text-[var(--ink)] relative cursor-pointer"
                  >
                    <Bell className="w-4 h-4" />
                  </button>
                  {notifOpen && (
                    <div className="surface-strong absolute right-0 mt-2 w-72 p-4 z-50 text-xs space-y-1.5">
                      <div className="font-semibold text-[var(--ink)]">(Workspace Status)</div>
                      <p className="text-[var(--ink-soft)]">
                        Active pack: {activePack.display_name}. Connected to live backend.
                      </p>
                    </div>
                  )}
                </div>

                <Link href="/profile" title={user?.name || "Profile"}>
                  <UserAvatar name={user?.name || "Learner"} size={28} />
                </Link>

                <button
                  type="button"
                  onClick={logoutUser}
                  title="Sign out"
                  aria-label="Sign out"
                  className="w-8 h-8 rounded-none border border-[var(--line)] bg-white/80 hover:border-[var(--danger)] hover:text-[var(--danger)] grid place-items-center text-[var(--ink)] cursor-pointer"
                >
                  <LogOut className="w-3.5 h-3.5" />
                </button>
              </>
            )}

            {hydrated && !isAuthenticated && (
              <div className="flex items-center gap-2">
                <Link
                  href="/login"
                  className="text-xs font-semibold px-3 py-1.5 rounded-none border border-[var(--ink)] bg-white hover:bg-[var(--accent-soft)] text-[var(--ink)]"
                >
                  Sign in
                </Link>
                <Link
                  href="/register"
                  className="btn-wipe text-xs font-semibold px-3 py-1.5 rounded-none bg-[var(--ink)] text-white"
                >
                  <span>Get started</span>
                </Link>
              </div>
            )}
          </div>
        </div>

        {/* Always-Visible Horizontal Workspace Taskbar Strip */}
        <div className="border-t border-[var(--line)]">
          <nav
            aria-label="Workspace navigation"
            className="max-w-[1320px] mx-auto px-3 sm:px-6 h-11 flex items-center gap-1 overflow-x-auto no-scrollbar"
          >
            {WORKSPACE_NAV.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`inline-flex items-center gap-1.5 h-7 px-2.5 sm:px-3 rounded-none text-xs whitespace-nowrap shrink-0 transition-colors ${
                    active
                      ? "bg-[var(--ink)] text-white font-semibold"
                      : "text-[var(--ink-soft)] hover:bg-white hover:text-[var(--ink)] font-medium"
                  }`}
                >
                  <Icon
                    className={`w-3.5 h-3.5 shrink-0 ${
                      item.pill && !active ? "text-[var(--signal)]" : ""
                    }`}
                  />
                  <span>{item.label}</span>
                  {item.pill && (
                    <span className={`text-[9px] font-bold tracking-wider px-1 py-0.5 ${active ? "bg-[var(--signal)] text-white" : "bg-[var(--signal-soft)] text-[var(--signal)]"}`}>
                      {item.pill}
                    </span>
                  )}
                </Link>
              );
            })}
          </nav>
        </div>
      </header>

      {isOffline && (
        <div className="fixed top-[92px] left-0 right-0 z-30 bg-[var(--danger)] text-white text-xs px-4 py-1.5 flex items-center justify-center gap-2">
          <WifiOff className="w-3.5 h-3.5" /> Offline mode active — unable to reach live server.
        </div>
      )}

      {/* Main Content Area (starts clearly below top translucent taskbar; scrolls underneath it) */}
      <main className="w-full max-w-[1240px] mx-auto px-4 sm:px-8 pt-28 pb-10 flex-1">
        {!hydrated ? (
          <div className="space-y-4 py-6">
            <div className="h-8 w-56 rounded-lg bg-[#E4EAF1] animate-pulse" />
            <div className="h-44 rounded-xl bg-[#E4EAF1]/70 animate-pulse" />
          </div>
        ) : !isAuthenticated ? (
          <LoginGate featureName={crumb} />
        ) : (
          children
        )}
      </main>

      {/* Prototype Minimal Footer */}
      <footer className="border-t border-[var(--line)] max-w-[1240px] w-full mx-auto px-4 sm:px-8 py-4 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#9AA5B1]">
        <span>© 2026 Vidhwan Labs</span>
        <span>
          Built for steady progress <strong className="text-[var(--signal)]">✳</strong>
        </span>
        <Link href="/profile" className="hover:text-[var(--ink)]">
          Help &amp; preferences
        </Link>
      </footer>

      {/* Sarvam AI Slide-Over Drawer */}
      {bridgeOpen && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div className="flex-1 bg-black/30" onClick={() => setBridgeOpen(false)} />
          <aside className="w-full max-w-sm bg-white border-l border-[var(--line)] h-full p-5 overflow-y-auto shadow-xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-[var(--line)]">
              <div className="flex items-center gap-2">
                <Languages className="w-4 h-4 text-[var(--accent)]" />
                <h2 className="text-sm font-semibold text-[var(--ink)]">Sarvam AI Regional Bridge</h2>
              </div>
              <button
                type="button"
                onClick={() => setBridgeOpen(false)}
                className="p-1 text-[var(--ink-soft)] cursor-pointer"
                aria-label="Close language bridge"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-[var(--ink)] mb-1">Language (11)</label>
                <select
                  value={regionalLanguage}
                  onChange={(e) => updateLocalePreference({ language: e.target.value })}
                  className="w-full rounded-[var(--radius-sm)] border border-[var(--line)] px-3 py-2 text-xs bg-white"
                >
                  {SARVAM_LANGUAGES.map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.label} ({l.nativeLabel})
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex gap-2">
                {["regional_bridge", "direct_english"].map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => updateLocalePreference({ learningMode: m })}
                    className={`flex-1 py-1.5 rounded-[var(--radius-sm)] text-xs font-medium border cursor-pointer ${
                      learningMode === m
                        ? "bg-[var(--accent-soft)] text-[var(--accent)] border-[var(--accent)]"
                        : "bg-[var(--paper)] text-[var(--ink-soft)] border-[var(--line)]"
                    }`}
                  >
                    {m === "regional_bridge" ? "Regional Bridge" : "Direct English"}
                  </button>
                ))}
              </div>

              <form onSubmit={handleBridge} className="space-y-2.5 pt-2">
                <textarea
                  rows={3}
                  value={bridgePhrase}
                  onChange={(e) => setBridgePhrase(e.target.value)}
                  placeholder="Type a sentence in your regional language or Hinglish..."
                  className="w-full rounded-[var(--radius-sm)] border border-[var(--line)] p-2.5 text-xs"
                />
                <Button type="submit" variant="primary" size="sm" loading={bridging} className="w-full">
                  Bridge to English
                </Button>
              </form>

              {bridgeResult && (
                <div className="p-3.5 rounded-[var(--radius-sm)] bg-[var(--paper)] border border-[var(--line)] space-y-2 text-xs">
                  {bridgeResult.simple_english && (
                    <div>
                      <div className="font-semibold text-[var(--ink)]">Simple English</div>
                      <p className="text-[var(--ink-soft)]">{bridgeResult.simple_english}</p>
                    </div>
                  )}
                  {bridgeResult.polite_english && (
                    <div>
                      <div className="font-semibold text-[var(--signal)]">Polite English</div>
                      <p className="text-[var(--ink-soft)]">{bridgeResult.polite_english}</p>
                    </div>
                  )}
                  {bridgeResult.regional_explanation && (
                    <p className="pt-1 border-t border-[var(--line)] text-[var(--ink-soft)]">
                      {bridgeResult.regional_explanation}
                    </p>
                  )}
                </div>
              )}
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}

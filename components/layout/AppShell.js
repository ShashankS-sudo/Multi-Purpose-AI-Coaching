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
  Menu,
  X,
  LogOut,
  LogIn,
  WifiOff,
} from "lucide-react";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import LoginGate from "@/components/auth/LoginGate";
import { useApp } from "./AppProvider";
import { RUNNABLE_PACKS, SARVAM_LANGUAGES } from "@/config/packs";
import { apiRequest } from "@/lib/apiRequest";
import { UserAvatar } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

const LEARN_NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutGrid },
  { href: "/learning-plan", label: "Learning plan", icon: Clock3 },
  { href: "/practice", label: "Practice", icon: Zap },
  { href: "/aptitude", label: "Aptitude", icon: Compass },
  { href: "/coding", label: "Coding", icon: Code2 },
  { href: "/interview", label: "Interview", icon: MessagesSquare },
  { href: "/resume", label: "Resume review", icon: FileText },
  { href: "/assessment", label: "Assessment", icon: Target },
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
    userRole,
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
  const [mobileOpen, setMobileOpen] = useState(false);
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
    const match = LEARN_NAV.find((n) => n.label.toLowerCase().includes(q));
    if (match) {
      router.push(match.href);
    } else if (q.includes("coach")) {
      router.push("/coach");
    } else if (q.includes("profile") || q.includes("setting")) {
      router.push("/profile");
    } else if (q.includes("admin")) {
      router.push("/admin");
    } else {
      router.push("/aptitude");
    }
    setSearchQuery("");
  }

  const sidebarInner = (
    <div className="flex flex-col h-full bg-white/90 backdrop-blur-md border-r border-[var(--line)] px-4 pt-5 pb-4 relative">
      {/* Mobile-only Brand Lockup (Desktop brand sits inside top-0 taskbar) */}
      <div className="px-2 pb-5 md:hidden">
        <Link href="/" className="focus-ring rounded-md inline-flex" onClick={() => setMobileOpen(false)}>
          <VidhwanLogo size={28} />
        </Link>
      </div>

      {/* Workspace Pack Switcher (Prototype Format) */}
      <div className="text-[10px] font-bold tracking-[1.2px] text-[#98A4B2] px-2 pb-2">
        WORKSPACE
      </div>
      <div className="relative mb-6">
        <button
          type="button"
          onClick={() => setPackMenuOpen((o) => !o)}
          className="w-full flex items-center gap-2.5 px-2.5 py-2 rounded-[10px] border border-[var(--line)] bg-white hover:bg-[var(--paper)] transition-colors text-left cursor-pointer"
        >
          <span
            className="w-7 h-7 rounded-[8px] grid place-items-center font-bold text-xs shrink-0"
            style={{ background: activePack.accent_soft, color: activePack.accent_color }}
          >
            {activePack.display_name.charAt(0)}
          </span>
          <div className="min-w-0 flex-1">
            <div className="text-xs font-semibold text-[var(--ink)] truncate">
              {activePack.display_name}
            </div>
            <div className="text-[10px] text-[#8793A2]">Learning workspace</div>
          </div>
          <ChevronDown className="w-4 h-4 text-[#748195] shrink-0" />
        </button>

        {packMenuOpen && (
          <div className="absolute left-0 right-0 mt-1.5 p-1.5 bg-white border border-[var(--line)] rounded-[10px] shadow-lg z-30 space-y-0.5">
            {RUNNABLE_PACKS.map((p) => (
              <button
                key={p.pack_id}
                type="button"
                onClick={() => {
                  switchPack(p.pack_id);
                  setPackMenuOpen(false);
                  notify(`${p.display_name} selected`, "success");
                }}
                className="w-full text-left px-2.5 py-2 rounded-[7px] text-xs text-[var(--ink)] hover:bg-[var(--paper)] flex items-center gap-2.5 cursor-pointer"
              >
                <span className="w-2 h-2 rounded-full shrink-0" style={{ background: p.accent_color }} />
                <span className="truncate">{p.display_name}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* LEARN Group */}
      <div className="flex-1 overflow-y-auto space-y-6 pr-0.5">
        <div>
          <div className="text-[10px] font-bold tracking-[1.2px] text-[#98A4B2] px-2 pb-2">
            LEARN
          </div>
          <nav className="space-y-0.5" aria-label="Learn modules">
            {LEARN_NAV.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={`flex items-center gap-3 h-9 px-3 rounded-[8px] text-[13px] transition-colors ${
                    active
                      ? "bg-[var(--accent-soft)] text-[var(--accent)] font-semibold"
                      : "text-[#69778A] hover:bg-[#F6F8FA] hover:text-[var(--ink)] font-medium"
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        {/* PERSONAL Group */}
        <div>
          <div className="text-[10px] font-bold tracking-[1.2px] text-[#98A4B2] px-2 pb-2">
            PERSONAL
          </div>
          <nav className="space-y-0.5" aria-label="Personal settings">
            <Link
              href="/coach"
              onClick={() => setMobileOpen(false)}
              className={`flex items-center gap-3 h-9 px-3 rounded-[8px] text-[13px] transition-colors ${
                pathname === "/coach"
                  ? "bg-[var(--accent-soft)] text-[var(--accent)] font-semibold"
                  : "text-[#69778A] hover:bg-[#F6F8FA] hover:text-[var(--ink)] font-medium"
              }`}
            >
              <Sparkles className="w-4 h-4 shrink-0 text-[var(--signal)]" />
              <span>AI coach</span>
              <span className="ml-auto text-[9px] font-bold tracking-wider px-1.5 py-0.5 rounded bg-[var(--signal-soft)] text-[var(--signal)]">
                NEW
              </span>
            </Link>

            <Link
              href="/profile"
              onClick={() => setMobileOpen(false)}
              className={`flex items-center gap-3 h-9 px-3 rounded-[8px] text-[13px] transition-colors ${
                pathname === "/profile"
                  ? "bg-[var(--accent-soft)] text-[var(--accent)] font-semibold"
                  : "text-[#69778A] hover:bg-[#F6F8FA] hover:text-[var(--ink)] font-medium"
              }`}
            >
              <UserCircle2 className="w-4 h-4 shrink-0" />
              <span>Profile &amp; settings</span>
            </Link>

            <Link
              href="/admin"
              onClick={() => setMobileOpen(false)}
              className={`flex items-center gap-3 h-9 px-3 rounded-[8px] text-[13px] transition-colors ${
                pathname === "/admin"
                  ? "bg-[var(--accent-soft)] text-[var(--accent)] font-semibold"
                  : "text-[#69778A] hover:bg-[#F6F8FA] hover:text-[var(--ink)] font-medium"
              }`}
            >
              <ShieldCheck className="w-4 h-4 shrink-0" />
              <span>Admin</span>
            </Link>
          </nav>
        </div>
      </div>

      {/* User Session Footer */}
      <div className="pt-4 mt-auto">
        <div className="pt-3 border-t border-[var(--line)] flex items-center gap-2.5">
          <UserAvatar name={isAuthenticated ? (user?.name || "Vidhwan Learner") : "Guest"} size={30} />
          <div className="min-w-0 flex-1">
            <div className="text-[11px] font-semibold text-[var(--ink)] truncate">
              {isAuthenticated ? (user?.name || "Learner") : "Not signed in"}
            </div>
            <div className="text-[10px] text-[#8B96A5] capitalize truncate">
              {isAuthenticated ? `${userRole} account` : "Login required"}
            </div>
          </div>
          {isAuthenticated ? (
            <button
              type="button"
              onClick={logoutUser}
              title="Sign out"
              className="p-1.5 rounded-md text-[#748195] hover:text-[var(--danger)] hover:bg-[#F2F5F8] cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          ) : (
            <Link
              href="/login"
              title="Sign in"
              className="p-1.5 rounded-md text-[var(--accent)] hover:bg-[var(--accent-soft)]"
            >
              <LogIn className="w-3.5 h-3.5" />
            </Link>
          )}
        </div>
      </div>
    </div>
  );

  const crumb = CRUMB_LABELS[pathname] || "Workspace";

  return (
    <div className="min-h-screen bg-[var(--paper)] flex flex-col">
      {/* Pushed-Up Full-Width Translucent Taskbar (56px flush at top: 0) */}
      <header
        className="fixed top-0 left-0 right-0 z-30 h-14 border-b border-[#DBE3EA]/70 px-4 sm:px-6 flex items-center justify-between gap-4 backdrop-blur-xl backdrop-saturate-150"
        style={{ background: "rgba(255, 255, 255, 0.56)" }}
      >
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
            className="md:hidden w-8 h-8 rounded-[7px] grid place-items-center text-[#748195] hover:bg-white/60 cursor-pointer"
          >
            <Menu className="w-4 h-4" />
          </button>
          <Link href="/" className="focus-ring rounded-md inline-flex shrink-0">
            <VidhwanLogo size={26} />
          </Link>
          <span className="hidden sm:inline-block h-4 w-px bg-[var(--line)] mx-1" />
          <div className="hidden sm:flex items-center gap-2 text-xs truncate">
            <span className="text-[#8B97A6]">Workspace</span>
            <span className="text-[#CBD4DF]">/</span>
            <strong className="font-semibold text-[var(--ink)]">{crumb}</strong>
          </div>
        </div>

        <div className="flex items-center gap-2.5 sm:gap-3">
          {isAuthenticated && (
            <>
              <form
                onSubmit={handleSearch}
                className="hidden sm:flex items-center gap-2 h-[32px] w-48 lg:w-60 px-3 rounded-[7px] border border-[var(--line)]/80 bg-white/60 text-[#748195]"
              >
                <Search className="w-3.5 h-3.5 shrink-0" />
                <input
                  type="search"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search workspace..."
                  aria-label="Search"
                  className="w-full text-xs text-[var(--ink)] bg-transparent focus:outline-none"
                />
              </form>

              {!lowBandwidth && (
                <button
                  type="button"
                  onClick={() => setBridgeOpen(true)}
                  className="h-[32px] px-2.5 rounded-[7px] border border-[var(--line)]/80 bg-white/65 hover:bg-white text-xs font-medium text-[var(--ink-soft)] inline-flex items-center gap-1.5 cursor-pointer"
                >
                  <Languages className="w-3.5 h-3.5 text-[var(--accent)]" />
                  <span className="hidden lg:inline">Language Bridge</span>
                </button>
              )}

              <div className="relative">
                <button
                  type="button"
                  onClick={() => setNotifOpen((o) => !o)}
                  aria-label="Notifications"
                  className="w-8 h-8 rounded-[7px] grid place-items-center text-[#526175] hover:bg-white/70 relative cursor-pointer"
                >
                  <Bell className="w-4 h-4" />
                </button>
                {notifOpen && (
                  <div className="surface absolute right-0 mt-2 w-72 p-4 shadow-lg z-30 text-xs space-y-1.5">
                    <div className="font-semibold text-[var(--ink)]">Workspace Status</div>
                    <p className="text-[var(--ink-soft)]">
                      Active pack: {activePack.display_name}. Connected to live backend.
                    </p>
                  </div>
                )}
              </div>

              <Link href="/profile" className="hidden sm:inline-flex">
                <UserAvatar name={user?.name || "Learner"} size={28} />
              </Link>
            </>
          )}

          {hydrated && !isAuthenticated && (
            <div className="flex items-center gap-2">
              <Link
                href="/login"
                className="text-xs font-semibold px-3 py-1.5 rounded-[7px] border border-[var(--line)] bg-white/75 hover:bg-white text-[var(--ink)]"
              >
                Sign in
              </Link>
              <Link
                href="/register"
                className="text-xs font-semibold px-3 py-1.5 rounded-[7px] bg-[var(--accent)] hover:brightness-95 text-white"
              >
                Get started
              </Link>
            </div>
          )}
        </div>
      </header>

      <div className="flex flex-1 pt-14">
        {/* Desktop Fixed 248px Sidebar (anchored below pushed-up topbar) */}
        <aside className="hidden md:block w-[248px] shrink-0">
          <div className="fixed top-14 bottom-0 left-0 w-[248px] z-20">{sidebarInner}</div>
        </aside>

        {/* Mobile Drawer */}
        {mobileOpen && (
          <div className="fixed inset-0 z-50 md:hidden flex">
            <div className="w-[260px] h-full shadow-xl">{sidebarInner}</div>
            <div className="flex-1 bg-black/40" onClick={() => setMobileOpen(false)} />
          </div>
        )}

        {/* Main Column */}
        <div className="flex-1 min-w-0 flex flex-col min-h-[calc(100vh-3.5rem)]">
          {isOffline && (
            <div className="bg-[var(--danger)] text-white text-xs px-4 py-1.5 flex items-center justify-center gap-2">
              <WifiOff className="w-3.5 h-3.5" /> Offline mode active — unable to reach live server.
            </div>
          )}

          <main className="w-full max-w-[1200px] mx-auto px-4 sm:px-8 lg:px-10 py-8 flex-1">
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
          <footer className="border-t border-[var(--line)] px-4 sm:px-8 lg:px-10 py-4 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#9AA5B1]">
            <span>© 2026 Vidhwan Labs</span>
            <span>
              Built for steady progress <strong className="text-[var(--signal)]">✳</strong>
            </span>
            <Link href="/profile" className="hover:text-[var(--ink)]">
              Help &amp; preferences
            </Link>
          </footer>
        </div>
      </div>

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

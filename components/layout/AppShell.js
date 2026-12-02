"use client";

import { useEffect, useRef, useState } from "react";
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
  ChevronDown,
  Search,
  Bell,
  Languages,
  LogOut,
  WifiOff,
  Check,
} from "lucide-react";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import LoginGate from "@/components/auth/LoginGate";
import { useApp } from "./AppProvider";
import { RUNNABLE_PACKS, SARVAM_LANGUAGES, isRouteSupportedForPack } from "@/config/packs";
import { UserAvatar } from "@/components/ui/Badge";

const WORKSPACE_NAV = [
  { href: "/dashboard", label: "Dashboard", labelKey: "nav.dashboard", icon: LayoutGrid },
  { href: "/learning-plan", label: "Learning plan", labelKey: "nav.learning_plan", icon: Clock3 },
  { href: "/practice", label: "Practice", labelKey: "nav.practice", icon: Zap },
  { href: "/aptitude", label: "Aptitude", labelKey: "nav.aptitude", icon: Compass },
  { href: "/coding", label: "Coding", labelKey: "nav.coding", icon: Code2 },
  { href: "/interview", label: "Interview", labelKey: "nav.interview", icon: MessagesSquare },
  { href: "/resume", label: "Resume", labelKey: "nav.resume", icon: FileText },
  { href: "/assessment", label: "Assessment", labelKey: "nav.assessment", icon: Target },
  { href: "/coach", label: "AI coach", labelKey: "nav.coach", icon: Sparkles, pill: "NEW" },
  { href: "/profile", label: "Profile", labelKey: "nav.profile", icon: UserCircle2 },
];

const SHORT_LANG_CODE = {
  "en-IN": "EN",
  "hi-IN": "हि",
  "kn-IN": "ಕ",
};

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
    regionalLanguage,
    learningMode,
    updateLocalePreference,
    t,
    notify,
  } = useApp();

  const visibleNav = hydrated
    ? WORKSPACE_NAV.filter((item) =>
        isRouteSupportedForPack(activePack.pack_id, item.href)
      )
    : [];

  const routeSupported =
    !hydrated ||
    !isAuthenticated ||
    isRouteSupportedForPack(activePack.pack_id, pathname);

  useEffect(() => {
    if (hydrated && isAuthenticated && !isRouteSupportedForPack(activePack.pack_id, pathname)) {
      router.replace("/dashboard");
    }
  }, [hydrated, isAuthenticated, activePack.pack_id, pathname, router]);

  const [packMenuOpen, setPackMenuOpen] = useState(false);
  const [bridgeOpen, setBridgeOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  const packMenuRef = useRef(null);
  const bridgeRef = useRef(null);
  const bridgeBtnRef = useRef(null);
  const notifRef = useRef(null);

  useEffect(() => {
    function handleOutsideClick(e) {
      if (packMenuRef.current && !packMenuRef.current.contains(e.target)) {
        setPackMenuOpen(false);
      }
      if (bridgeRef.current && !bridgeRef.current.contains(e.target)) {
        setBridgeOpen(false);
      }
      if (notifRef.current && !notifRef.current.contains(e.target)) {
        setNotifOpen(false);
      }
    }
    function handleKeyDown(e) {
      if (e.key === "Escape") {
        const wasBridgeOpen = bridgeOpen;
        setPackMenuOpen(false);
        setBridgeOpen(false);
        setNotifOpen(false);
        if (wasBridgeOpen) bridgeBtnRef.current?.focus();
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [bridgeOpen]);

  function handleSearch(e) {
    e.preventDefault();
    const q = searchQuery.trim().toLowerCase();
    if (!q) return;
    const match = visibleNav.find(
      (n) =>
        n.label.toLowerCase().includes(q) ||
        t(n.labelKey, n.label).toLowerCase().includes(q)
    );
    if (match) {
      router.push(match.href);
    } else if (q.includes("setting")) {
      router.push("/profile");
    } else {
      router.push(visibleNav[0]?.href || "/dashboard");
    }
    setSearchQuery("");
  }

  const crumb = CRUMB_LABELS[pathname] || "Workspace";

  return (
    <div className="min-h-[100svh] bg-[var(--paper)] flex flex-col">
      {/* Unified Fixed Top Translucent Taskbar (replaces left sidebar across all viewports) */}
      <header
        className="fixed top-0 left-0 right-0 z-40 border-b border-[var(--ink)] backdrop-blur-xl backdrop-saturate-150"
        style={{ background: "rgba(241, 245, 249, 0.80)" }}
      >
        {/* Top Utility Strip: Brand, Pack Switcher, Search, Language Bridge, Account */}
        <div className="max-w-[1440px] mx-auto px-3 sm:px-6 lg:px-8 h-10 flex items-center justify-between gap-2 sm:gap-3">
          <div className="flex items-center gap-2 sm:gap-3 min-w-0 flex-1">
            <Link href="/" className="focus-ring inline-flex shrink-0" aria-label="Vidhwan Labs Home">
              <VidhwanLogo size={26} />
            </Link>

            <span className="h-4 w-px bg-[var(--ink)]/25 shrink-0" />

            {/* Inline Pack Switcher */}
            <div ref={packMenuRef} className="relative min-w-0 flex-1 max-w-[125px] sm:max-w-[230px]">
              <button
                type="button"
                onClick={() => {
                  setBridgeOpen(false);
                  setNotifOpen(false);
                  setPackMenuOpen((o) => !o);
                }}
                aria-expanded={packMenuOpen}
                aria-haspopup="menu"
                className="w-full flex items-center gap-1.5 sm:gap-2 h-8 px-2 sm:px-2.5 rounded-none border border-[var(--ink)] bg-white/80 hover:bg-white transition-colors text-left cursor-pointer overflow-hidden"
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
                <div
                  role="menu"
                  className="absolute left-0 mt-1.5 w-60 p-1 bg-white border border-[var(--ink)] shadow-lg z-50 space-y-0.5"
                >
                  {RUNNABLE_PACKS.map((p) => (
                    <button
                      key={p.pack_id}
                      type="button"
                      role="menuitem"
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
                    placeholder={t("ui.search_placeholder", "Jump to module...")}
                    aria-label="Search modules"
                    className="w-full text-xs text-[var(--ink)] bg-transparent focus:outline-none"
                  />
                </form>

                {/* Compact Anchored Language Bridge Popover */}
                <div ref={bridgeRef} className="relative">
                  <button
                    ref={bridgeBtnRef}
                    type="button"
                    onClick={() => {
                      setPackMenuOpen(false);
                      setNotifOpen(false);
                      setBridgeOpen((o) => !o);
                    }}
                    aria-expanded={bridgeOpen}
                    aria-haspopup="menu"
                    aria-label={t("ui.language_bridge", "Language Bridge")}
                    className={`h-7 sm:h-8 px-2 sm:px-2.5 rounded-none border text-xs font-medium inline-flex items-center gap-1.5 cursor-pointer transition-colors ${
                      bridgeOpen
                        ? "border-[var(--ink)] bg-white text-[var(--ink)]"
                        : "border-[var(--line)] bg-white/80 hover:border-[var(--ink)] text-[var(--ink)]"
                    }`}
                  >
                    <Languages className="w-3.5 h-3.5 text-[var(--accent)] shrink-0" />
                    <span className="sm:hidden text-[11px] font-semibold">
                      {SHORT_LANG_CODE[regionalLanguage] || "EN"}
                    </span>
                    <span className="hidden sm:inline">{t("ui.language_bridge", "Language Bridge")}</span>
                    <ChevronDown className="w-3 h-3 text-[var(--ink-soft)] shrink-0" />
                  </button>

                  {bridgeOpen && (
                    <div
                      role="menu"
                      aria-label={t("ui.language_bridge", "Language Bridge")}
                      className="absolute right-0 mt-1.5 w-60 max-w-[calc(100vw-24px)] bg-white border border-[var(--ink)] shadow-lg z-50 p-2 space-y-2"
                    >
                      <div className="px-1.5 pt-0.5 flex items-center justify-between">
                        <span className="text-[10px] font-semibold uppercase tracking-wider text-[var(--ink-soft)]">
                          {t("ui.language", "Language")}
                        </span>
                        <span className="text-[10px] font-mono text-[var(--ink-soft)]">
                          {SHORT_LANG_CODE[regionalLanguage] || "EN"}
                        </span>
                      </div>

                      <div className="space-y-0.5">
                        {SARVAM_LANGUAGES.map((l) => {
                          const selected = regionalLanguage === l.code;
                          return (
                            <button
                              key={l.code}
                              type="button"
                              role="menuitemradio"
                              aria-checked={selected}
                              onClick={() => {
                                updateLocalePreference({ language: l.code });
                                setBridgeOpen(false);
                                bridgeBtnRef.current?.focus();
                              }}
                              className={`w-full text-left px-2.5 py-1.5 text-xs flex items-center justify-between gap-2 cursor-pointer transition-colors ${
                                selected
                                  ? "bg-[var(--accent-soft)] text-[var(--ink)] font-semibold"
                                  : "text-[var(--ink)] hover:bg-[var(--paper)]"
                              }`}
                            >
                              <span className="flex items-center gap-2 min-w-0">
                                <span className="truncate">{l.label}</span>
                                <span className="text-[11px] text-[var(--ink-soft)] truncate">
                                  {l.nativeLabel}
                                </span>
                              </span>
                              {selected && <Check className="w-3.5 h-3.5 text-[var(--accent)] shrink-0" />}
                            </button>
                          );
                        })}
                      </div>

                      <div className="border-t border-[var(--line)] pt-2 flex gap-1">
                        {["regional_bridge", "direct_english"].map((m) => (
                          <button
                            key={m}
                            type="button"
                            onClick={() => {
                              updateLocalePreference({ learningMode: m });
                              setBridgeOpen(false);
                              bridgeBtnRef.current?.focus();
                            }}
                            className={`flex-1 py-1 px-1.5 text-[11px] font-medium border cursor-pointer truncate ${
                              learningMode === m
                                ? "bg-[var(--accent-soft)] text-[var(--accent)] border-[var(--accent)]"
                                : "bg-[var(--paper)] text-[var(--ink-soft)] border-[var(--line)] hover:text-[var(--ink)]"
                            }`}
                          >
                            {m === "regional_bridge"
                              ? t("ui.mode_bridge", "Regional Bridge")
                              : t("ui.mode_direct", "Direct English")}
                          </button>
                        ))}
                      </div>

                      <div className="border-t border-[var(--line)] pt-1.5 px-1 flex items-center justify-between">
                        <Link
                          href="/practice"
                          onClick={() => setBridgeOpen(false)}
                          className="text-[11px] font-medium text-[var(--accent)] hover:underline"
                        >
                          {t("nav.practice", "Practice")} &rarr;
                        </Link>
                      </div>
                    </div>
                  )}
                </div>

                <div ref={notifRef} className="relative">
                  <button
                    type="button"
                    onClick={() => {
                      setPackMenuOpen(false);
                      setBridgeOpen(false);
                      setNotifOpen((o) => !o);
                    }}
                    aria-label="Notifications"
                    className="w-7 h-7 sm:w-8 sm:h-8 rounded-none border border-[var(--line)] bg-white/80 hover:border-[var(--ink)] grid place-items-center text-[var(--ink)] relative cursor-pointer"
                  >
                    <Bell className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                  </button>
                  {notifOpen && (
                    <div className="surface-strong absolute right-0 mt-2 w-72 p-4 z-50 text-xs space-y-1.5">
                      <div className="font-semibold text-[var(--ink)]">Workspace Status</div>
                      <p className="text-[var(--ink-soft)]">
                        Active track: {activePack.display_name}. Progress saves automatically.
                      </p>
                    </div>
                  )}
                </div>

                <Link href="/profile" title={user?.name || t("nav.profile", "Profile")}>
                  <UserAvatar name={user?.name || "Learner"} size={28} />
                </Link>

                <button
                  type="button"
                  onClick={logoutUser}
                  title={t("ui.sign_out", "Sign out")}
                  aria-label={t("ui.sign_out", "Sign out")}
                  className="w-7 h-7 sm:w-8 sm:h-8 rounded-none border border-[var(--line)] bg-white/80 hover:border-[var(--danger)] hover:text-[var(--danger)] grid place-items-center text-[var(--ink)] cursor-pointer"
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
                  {t("ui.sign_in", "Sign in")}
                </Link>
                <Link
                  href="/register"
                  className="btn-wipe text-xs font-semibold px-3 py-1.5 rounded-none bg-[var(--ink)] text-white"
                >
                  <span>{t("ui.get_started", "Get started")}</span>
                </Link>
              </div>
            )}
          </div>
        </div>

        {/* Always-Visible Horizontal Workspace Taskbar Strip */}
        <div className="border-t border-[var(--line)]">
          <nav
            aria-label="Workspace navigation"
            className="max-w-[1440px] mx-auto px-3 sm:px-6 lg:px-8 h-9 flex items-center gap-1 overflow-x-auto no-scrollbar"
          >
            {visibleNav.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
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
                  <span>{t(item.labelKey, item.label)}</span>
                  {item.pill && (
                    <span
                      className={`text-[9px] font-bold tracking-wider px-1 py-0.5 ${
                        active ? "bg-[var(--signal)] text-white" : "bg-[var(--signal-soft)] text-[var(--signal)]"
                      }`}
                    >
                      {t("ui.new_pill", item.pill)}
                    </span>
                  )}
                </Link>
              );
            })}
          </nav>
        </div>
      </header>

      {isOffline && (
        <div className="fixed top-[77px] left-0 right-0 z-30 bg-[var(--danger)] text-white text-xs px-4 py-1.5 flex items-center justify-center gap-2">
          <WifiOff className="w-3.5 h-3.5" /> Offline mode active — unable to reach live server.
        </div>
      )}

      {/* Main Content Area (occupies remaining 100svh seamlessly below header) */}
      <main className="w-full max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 pt-[92px] pb-6 flex-1 flex flex-col">
        {!hydrated ? (
          <div className="space-y-4 py-6">
            <div className="h-8 w-56 rounded-none bg-[#E4EAF1] animate-pulse" />
            <div className="h-44 rounded-none bg-[#E4EAF1]/70 animate-pulse" />
          </div>
        ) : !isAuthenticated ? (
          <LoginGate featureName={crumb} />
        ) : !routeSupported ? (
          <div className="surface-strong p-6 max-w-lg mx-auto my-8 text-center space-y-2">
            <div className="text-sm font-semibold text-[var(--ink)]">
              Module not available in {activePack.display_name}
            </div>
            <p className="text-xs text-[var(--ink-soft)]">
              Redirecting you to your {activePack.display_name} dashboard...
            </p>
          </div>
        ) : (
          children
        )}
      </main>

      {/* Compact Grounded Footer */}
      <footer className="mt-auto border-t border-[var(--line)] max-w-[1440px] w-full mx-auto px-4 sm:px-6 lg:px-8 py-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[var(--ink-soft)]">
        <span>Vidhwan Labs</span>
        <Link href="/profile" className="hover:text-[var(--ink)] underline-offset-2 hover:underline">
          {t("ui.preferences", "Preferences & Support")}
        </Link>
      </footer>
    </div>
  );
}

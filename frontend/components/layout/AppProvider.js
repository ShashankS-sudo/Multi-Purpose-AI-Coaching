"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { getPack, getSafety, TENANTS } from "@/config/packs";
import { clearApiCache } from "@/lib/apiRequest";

const AppContext = createContext(null);

const LS = {
  tenant: "vidhwan_tenant_id",
  token: "vidhwan_auth_token",
  user: "vidhwan_user",
  role: "vidhwan_user_role",
  pack: "vidhwan_active_pack",
  localePref: "vidhwan_locale_pref",
  lowBandwidth: "vidhwan_low_bandwidth",
  largeText: "vidhwan_large_text",
};

const DEFAULT_TENANT_ID = "00000000-0000-0000-0000-000000000001";

function read(key, fallback) {
  if (typeof window === "undefined") return fallback;
  try {
    const v = window.localStorage.getItem(key);
    return v === null ? fallback : v;
  } catch {
    return fallback;
  }
}

function readJSON(key, fallback) {
  if (typeof window === "undefined") return fallback;
  try {
    const v = window.localStorage.getItem(key);
    return v ? JSON.parse(v) : fallback;
  } catch {
    return fallback;
  }
}

function write(key, value) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(key, value);
  } catch {}
}

function writeJSON(key, value) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {}
}

export function AppProvider({ children }) {
  const [hydrated, setHydrated] = useState(false);
  const [user, setUser] = useState(null);
  const [userRole, setUserRole] = useState("student");
  const [tenantId, setTenantId] = useState(DEFAULT_TENANT_ID);
  const [activePackId, setActivePackId] = useState("placement_engineering");
  const [localePref, setLocalePref] = useState({
    state: "Karnataka",
    learningMode: "regional_bridge",
    language: "kn-IN",
  });
  const [lowBandwidth, setLowBandwidth] = useState(false);
  const [largeText, setLargeText] = useState(false);
  const [isOffline, setIsOffline] = useState(false);
  const [toasts, setToasts] = useState([]);

  useEffect(() => {
    setUser(readJSON(LS.user, null));
    setUserRole(read(LS.role, "student"));
    setTenantId(read(LS.tenant, DEFAULT_TENANT_ID));
    setActivePackId(read(LS.pack, "placement_engineering"));
    setLocalePref(
      readJSON(LS.localePref, {
        state: "Karnataka",
        learningMode: "regional_bridge",
        language: "kn-IN",
      })
    );
    setLowBandwidth(read(LS.lowBandwidth, "false") === "true");
    setLargeText(read(LS.largeText, "false") === "true");
    setIsOffline(typeof navigator !== "undefined" ? !navigator.onLine : false);
    setHydrated(true);

    const goOnline = () => setIsOffline(false);
    const goOffline = () => setIsOffline(true);
    window.addEventListener("online", goOnline);
    window.addEventListener("offline", goOffline);
    return () => {
      window.removeEventListener("online", goOnline);
      window.removeEventListener("offline", goOffline);
    };
  }, []);

  useEffect(() => {
    const html = document.documentElement;
    html.classList.toggle("a11y-large-text", largeText);
    html.classList.toggle("mode-low-bandwidth", lowBandwidth);
  }, [largeText, lowBandwidth]);

  useEffect(() => {
    const pack = getPack(activePackId);
    document.documentElement.style.setProperty("--accent", pack.accent_color);
    document.documentElement.style.setProperty("--accent-soft", pack.accent_soft);
  }, [activePackId]);

  const notify = useCallback((message, tone = "info") => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev.slice(-2), { id, message, tone }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3600);
  }, []);

  const switchTenant = useCallback((id) => {
    setTenantId(id);
    write(LS.tenant, id);
    clearApiCache();
    const tenant = TENANTS[id];
    if (tenant?.default_pack) {
      setActivePackId(tenant.default_pack);
      write(LS.pack, tenant.default_pack);
    }
  }, []);

  const updateUserSession = useCallback((nextUser, token, role) => {
    setUser(nextUser);
    writeJSON(LS.user, nextUser);
    if (token) write(LS.token, token);
    const nextRole = role || nextUser?.role || "student";
    setUserRole(nextRole);
    write(LS.role, nextRole);
  }, []);

  const switchRole = useCallback((nextRole) => {
    setUserRole(nextRole);
    write(LS.role, nextRole);
  }, []);

  const logoutUser = useCallback(() => {
    setUser(null);
    setUserRole("student");
    try {
      window.localStorage.removeItem(LS.user);
      window.localStorage.removeItem(LS.token);
      window.localStorage.removeItem(LS.role);
    } catch {}
    clearApiCache();
  }, []);

  const switchPack = useCallback((packId) => {
    setActivePackId(packId);
    write(LS.pack, packId);
    clearApiCache();
  }, []);

  const updateLocalePreference = useCallback((pref) => {
    setLocalePref((prev) => {
      const merged = { ...prev, ...pref };
      writeJSON(LS.localePref, merged);
      return merged;
    });
  }, []);

  const toggleLowBandwidth = useCallback(() => {
    setLowBandwidth((prev) => {
      const next = !prev;
      write(LS.lowBandwidth, String(next));
      return next;
    });
  }, []);

  const toggleLargeText = useCallback(() => {
    setLargeText((prev) => {
      const next = !prev;
      write(LS.largeText, String(next));
      return next;
    });
  }, []);

  const pack = useMemo(() => getPack(activePackId), [activePackId]);
  const safetyProfile = useMemo(() => getSafety(activePackId), [activePackId]);

  const value = useMemo(
    () => ({
      hydrated,
      user,
      userRole,
      switchRole,
      isAuthenticated: Boolean(user),
      tenant: TENANTS[tenantId] || { id: tenantId, name: "Vidhwan Campus" },
      tenants: TENANTS,
      switchTenant,
      updateUserSession,
      logoutUser,
      activePack: pack,
      safetyProfile,
      switchPack,
      userState: localePref.state,
      learningMode: localePref.learningMode,
      regionalLanguage: localePref.language,
      updateLocalePreference,
      lowBandwidth,
      largeText,
      isOffline,
      toggleLowBandwidth,
      toggleLargeText,
      notify,
    }),
    [
      hydrated, user, userRole, switchRole, tenantId, switchTenant,
      updateUserSession, logoutUser, pack, safetyProfile, switchPack,
      localePref, updateLocalePreference, lowBandwidth, largeText, isOffline,
      toggleLowBandwidth, toggleLargeText, notify,
    ]
  );

  return (
    <AppContext.Provider value={value}>
      {children}
      {toasts.length > 0 && (
        <div
          aria-live="polite"
          className="fixed bottom-4 right-4 z-[90] flex flex-col gap-2 max-w-xs w-full pointer-events-none"
        >
          {toasts.map((t) => (
            <div
              key={t.id}
              className="pointer-events-auto surface px-4 py-3 shadow-lg text-xs font-medium flex items-center justify-between gap-2"
              style={{
                borderLeft: `3px solid ${
                  t.tone === "error" ? "var(--danger)" : t.tone === "success" ? "var(--signal)" : "var(--brand-orange)"
                }`,
              }}
            >
              <span className="text-[var(--ink)]">{t.message}</span>
            </div>
          ))}
        </div>
      )}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used within AppProvider");
  return ctx;
}

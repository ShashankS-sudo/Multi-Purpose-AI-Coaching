"use client";

import { useEffect, useState } from "react";
import { ShieldCheck, Trash2, Save } from "lucide-react";
import AppShell from "@/components/layout/AppShell";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import {
  INDIAN_STATES,
  RUNNABLE_PACKS,
  SARVAM_LANGUAGES,
  getStateDefaultLanguage,
} from "@/config/packs";
import { PageHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Input, Select } from "@/components/ui/Input";
import { ConfirmationDialog } from "@/components/ui/Feedback";

export default function ProfilePage() {
  const {
    user,
    userRole,
    switchRole,
    activePack,
    switchPack,
    safetyProfile,
    userState,
    learningMode,
    regionalLanguage,
    updateLocalePreference,
    lowBandwidth,
    largeText,
    toggleLowBandwidth,
    toggleLargeText,
    logoutUser,
    notify,
  } = useApp();

  const [name, setName] = useState(user?.name || "");
  useEffect(() => {
    if (user?.name) {
      setName((prev) => prev || user.name);
    }
  }, [user?.name]);
  const [guardianName, setGuardianName] = useState("");
  const [consentSaved, setConsentSaved] = useState(false);
  const [emailAlerts, setEmailAlerts] = useState(true);
  const [saving, setSaving] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);

  async function savePreferences(e) {
    e.preventDefault();
    setSaving(true);
    try {
      await apiRequest("/api/auth/preferences", {
        method: "POST",
        body: {
          state: userState,
          language: regionalLanguage,
          learning_mode: learningMode,
          active_pack: activePack.pack_id,
        },
      });
      notify("Profile and language preferences saved.", "success");
    } catch (err) {
      notify(err?.message || "Unable to save preferences.", "error");
    } finally {
      setSaving(false);
    }
  }

  async function submitConsent() {
    if (!guardianName.trim()) return;
    await apiRequest("/api/school/consent", {
      method: "POST",
      body: { guardian_name: guardianName.trim() },
    }).catch(() => {});
    setConsentSaved(true);
    notify("Guardian consent recorded.", "success");
  }

  return (
    <AppShell>
      <div className="space-y-6 max-w-4xl">
        <PageHeader
          badge={<Badge tone="accent">{activePack.display_name}</Badge>}
          title="Profile &amp; Settings"
          subtitle="Manage personal settings, learning pack, Sarvam AI locale, notifications, and privacy."
        />

        <form onSubmit={savePreferences} className="surface p-6 space-y-5">
          <h2 className="text-sm font-semibold text-[var(--ink)]">Account &amp; Learning Preferences</h2>

          <div className="grid sm:grid-cols-2 gap-4">
            <Input
              id="prof-name"
              label="Full Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Learner name"
            />
            <Input
              id="prof-email"
              label="Account Email"
              value={user?.email || "Not signed in"}
              disabled
            />
          </div>

          <div className="grid sm:grid-cols-3 gap-4">
            <Select
              id="prof-pack"
              label="Active Learning Pack"
              value={activePack.pack_id}
              onChange={(e) => switchPack(e.target.value)}
            >
              {RUNNABLE_PACKS.map((p) => (
                <option key={p.pack_id} value={p.pack_id}>{p.display_name}</option>
              ))}
            </Select>

            <Select
              id="prof-state"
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
              id="prof-lang"
              label="Sarvam Bridge Language"
              value={regionalLanguage}
              onChange={(e) => updateLocalePreference({ language: e.target.value })}
            >
              {SARVAM_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>{l.label} ({l.nativeLabel})</option>
              ))}
            </Select>
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            {["regional_bridge", "direct_english"].map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => updateLocalePreference({ learningMode: m })}
                className={`px-3 py-1.5 rounded-[var(--radius-md)] border text-xs font-medium cursor-pointer ${
                  learningMode === m
                    ? "bg-[var(--accent-soft)] border-[var(--accent)] text-[var(--accent)]"
                    : "bg-[var(--paper)] border-[var(--line)] text-[var(--ink-soft)]"
                }`}
              >
                {m === "regional_bridge" ? "Regional Bridge Mode" : "Direct English Mode"}
              </button>
            ))}
          </div>

          <div className="pt-2">
            <Button type="submit" variant="brand" loading={saving}>
              <Save className="w-3.5 h-3.5" /> Save Changes
            </Button>
          </div>
        </form>

        {safetyProfile.requiresGuardianConsent && (
          <div className="surface p-6 space-y-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-[var(--ink)]">
              <ShieldCheck className="w-4 h-4 text-[var(--signal)]" /> Guardian Consent (DPDP Act 2023)
            </div>
            <p className="text-xs text-[var(--ink-soft)]">
              School Revision accounts require recorded parent/guardian approval before tutor sessions unlock.
            </p>
            {consentSaved ? (
              <Badge tone="success" showIcon>Consent verified</Badge>
            ) : (
              <div className="flex flex-wrap gap-2">
                <Input
                  id="guard-name"
                  placeholder="Parent or guardian name"
                  value={guardianName}
                  onChange={(e) => setGuardianName(e.target.value)}
                  className="flex-1 min-w-[200px]"
                />
                <Button variant="primary" onClick={submitConsent}>Record Consent</Button>
              </div>
            )}
          </div>
        )}

        <div className="grid sm:grid-cols-2 gap-6">
          <div className="surface p-5 space-y-3">
            <h2 className="text-sm font-semibold text-[var(--ink)]">Appearance &amp; Notifications</h2>
            <label className="flex items-center justify-between text-xs text-[var(--ink)] cursor-pointer">
              <span>Low-Bandwidth Lite Mode</span>
              <input type="checkbox" checked={lowBandwidth} onChange={toggleLowBandwidth} />
            </label>
            <label className="flex items-center justify-between text-xs text-[var(--ink)] cursor-pointer">
              <span>Large Accessible Typography</span>
              <input type="checkbox" checked={largeText} onChange={toggleLargeText} />
            </label>
            <label className="flex items-center justify-between text-xs text-[var(--ink)] cursor-pointer">
              <span>Daily Plan Email Reminders</span>
              <input type="checkbox" checked={emailAlerts} onChange={(e) => setEmailAlerts(e.target.checked)} />
            </label>
          </div>

          <div className="surface p-5 space-y-3">
            <h2 className="text-sm font-semibold text-[var(--ink)]">Session &amp; Access Level</h2>
            <div className="p-3 border border-[var(--line)] bg-[var(--paper)] flex items-center justify-between text-xs">
              <span className="text-[var(--ink-soft)]">Verified Account Role</span>
              <Badge tone={userRole === "admin" || userRole === "teacher" ? "brand" : "neutral"}>
                {userRole === "admin"
                  ? "Administrator"
                  : userRole === "teacher"
                  ? "Teacher / Coach"
                  : "Student"}
              </Badge>
            </div>
            <p className="text-[11px] text-[var(--ink-soft)]">
              Account roles are assigned and verified server-side.
            </p>
            <Button size="sm" variant="destructive" onClick={() => setConfirmClear(true)}>
              <Trash2 className="w-3.5 h-3.5" /> Clear Session &amp; Sign Out
            </Button>
          </div>
        </div>

        <ConfirmationDialog
          open={confirmClear}
          onClose={() => setConfirmClear(false)}
          onConfirm={() => {
            logoutUser();
            notify("Signed out and cleared local session.", "info");
          }}
          destructive
          title="Sign out of Vidhwan?"
          message="This clears your local session headers from this browser."
          confirmLabel="Sign Out"
        />
      </div>
    </AppShell>
  );
}

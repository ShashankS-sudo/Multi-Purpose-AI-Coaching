"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, RotateCw, CheckCircle2 } from "lucide-react";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import {
  INDIAN_STATES,
  RUNNABLE_PACKS,
  SARVAM_LANGUAGES,
  getStateDefaultLanguage,
} from "@/config/packs";
import { Input, PasswordInput, Select } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";

export default function RegisterPage() {
  const router = useRouter();
  const { updateUserSession, switchPack, updateLocalePreference, notify } = useApp();

  const [step, setStep] = useState(0);
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    pack_id: "placement_engineering",
    guardian_consent: false,
  });
  const [locale, setLocale] = useState({
    state: "Karnataka",
    learning_mode: "regional_bridge",
    language: "kn-IN",
  });
  const [otp, setOtp] = useState("");
  const [devOtpHint, setDevOtpHint] = useState("");
  const [userSha, setUserSha] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleCreateAccount(e) {
    e.preventDefault();
    if (form.password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }
    if (form.pack_id === "school_revision" && !form.guardian_consent) {
      setError("Guardian consent is required for CBSE minor accounts under the DPDP Act 2023.");
      return;
    }

    setLoading(true);
    setError("");
    try {
      const res = await apiRequest("/api/auth/register", {
        method: "POST",
        allowMock: false,
        body: {
          name: form.name.trim(),
          email: form.email.trim(),
          password: form.password,
          age_band: form.pack_id === "school_revision" ? "minor_school" : "adult_standard",
          state: locale.state,
          learning_mode: locale.learning_mode,
          language: locale.language,
          active_pack: form.pack_id,
        },
      });
      setUserSha(res.user_sha_key || "");
      if (res.dev_otp_hint) setDevOtpHint(String(res.dev_otp_hint));
      switchPack(form.pack_id);
      setStep(1);
      notify("Account created — verify your email code.", "success");
    } catch (err) {
      setError(err?.message || "Could not register with these details.");
    } finally {
      setLoading(false);
    }
  }

  async function handleVerifyOtp(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await apiRequest("/api/auth/verify-otp", {
        method: "POST",
        allowMock: false,
        body: {
          email: form.email.trim(),
          otp: otp.trim(),
          user_sha_key: userSha,
          send_welcome: true,
        },
      });
      const sessionUser = {
        user_id: res.user_id,
        email: res.email,
        name: res.name,
        user_sha_key: res.user_sha_key || userSha,
        role: res.role || "student",
        active_pack: res.active_pack || form.pack_id,
      };
      updateUserSession(sessionUser, res.user_sha_key || userSha, sessionUser.role);

      if (form.pack_id === "school_revision" && form.guardian_consent) {
        await apiRequest("/api/school/consent", {
          method: "POST",
          body: { guardian_name: "Parent / Guardian" },
        }).catch(() => {});
      }

      setStep(2);
    } catch (err) {
      setError(err?.message || "OTP verification failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleSavePreferences(e) {
    e.preventDefault();
    setLoading(true);
    try {
      await apiRequest("/api/auth/preferences", {
        method: "POST",
        body: locale,
      }).catch(() => {});
      updateLocalePreference({
        state: locale.state,
        learningMode: locale.learning_mode,
        language: locale.language,
      });
      notify("Workspace configured cleanly!", "success");
      router.push("/dashboard");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 py-10 bg-[var(--paper)]">
      <div className="mb-6">
        <Link href="/"><VidhwanLogo size={38} /></Link>
      </div>

      <div className="surface w-full max-w-lg p-6 sm:p-8 shadow-sm">
        {/* Step Progress Bar */}
        <div className="grid grid-cols-3 gap-2 mb-6">
          {["Account", "Verify Email", "State & Language"].map((label, i) => (
            <div key={label} className="space-y-1">
              <div
                className="h-1.5 rounded-full transition-colors"
                style={{ background: i <= step ? "var(--accent)" : "var(--line)" }}
              />
              <div className={`text-[11px] font-medium ${i === step ? "text-[var(--ink)]" : "text-[var(--ink-soft)]"}`}>
                {label}
              </div>
            </div>
          ))}
        </div>

        {step === 0 && (
          <form onSubmit={handleCreateAccount} className="space-y-4">
            <div>
              <h1 className="font-display text-2xl font-bold text-[var(--ink)]">Create your Vidhwan account</h1>
              <p className="text-xs text-[var(--ink-soft)] mt-1">
                Start with your active learning pack. You can switch packs anytime.
              </p>
            </div>

            <div className="grid sm:grid-cols-2 gap-3.5">
              <Input
                id="reg-name"
                label="Full Name"
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="Aarav Sharma"
              />
              <Input
                id="reg-email"
                type="email"
                label="Email Address"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="aarav@example.com"
              />
            </div>

            <PasswordInput
              id="reg-password"
              label="Password (min. 6 characters)"
              required
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
            />

            <Select
              id="reg-pack"
              label="Primary Learning Pack"
              value={form.pack_id}
              onChange={(e) => setForm({ ...form, pack_id: e.target.value })}
            >
              {RUNNABLE_PACKS.map((p) => (
                <option key={p.pack_id} value={p.pack_id}>
                  {p.display_name} — {p.audience_label}
                </option>
              ))}
            </Select>

            {form.pack_id === "school_revision" && (
              <label className="flex items-start gap-2.5 p-3 rounded-[var(--radius-md)] bg-[var(--signal-soft)] border border-[var(--signal)]/30 text-xs text-[var(--ink)] cursor-pointer">
                <input
                  type="checkbox"
                  checked={form.guardian_consent}
                  onChange={(e) => setForm({ ...form, guardian_consent: e.target.checked })}
                  className="mt-0.5"
                />
                <span>
                  Guardian Consent: I confirm a parent or guardian has approved this CBSE minor learner workspace (DPDP Act 2023).
                </span>
              </label>
            )}

            {error && (
              <div role="alert" className="p-3 rounded-[var(--radius-md)] bg-[var(--danger-soft)] text-xs text-[var(--danger)] font-medium">
                {error}
              </div>
            )}

            <Button type="submit" variant="brand" size="lg" loading={loading} className="w-full">
              Create Account <ArrowRight className="w-4 h-4" />
            </Button>

            <p className="text-xs text-center text-[var(--ink-soft)]">
              Already have an account?{" "}
              <Link href="/login" className="font-semibold text-[var(--accent)] hover:underline">
                Sign in
              </Link>
            </p>
          </form>
        )}

        {step === 1 && (
          <form onSubmit={handleVerifyOtp} className="space-y-4">
            <h1 className="font-display text-2xl font-bold text-[var(--ink)]">Verify your email</h1>
            <p className="text-xs text-[var(--ink-soft)]">
              Enter the 6-digit verification code sent to <strong className="text-[var(--ink)]">{form.email}</strong>.
            </p>

            {devOtpHint && (
              <div className="p-3 rounded-[var(--radius-md)] bg-[var(--accent-soft)] text-xs text-[var(--accent)]">
                Local dev OTP code: <strong className="font-mono text-sm">{devOtpHint}</strong>
              </div>
            )}

            <Input
              id="reg-otp"
              label="6-Digit OTP"
              value={otp}
              onChange={(e) => setOtp(e.target.value)}
              maxLength={6}
              required
              placeholder="000000"
            />

            {error && (
              <div role="alert" className="p-3 rounded-[var(--radius-md)] bg-[var(--danger-soft)] text-xs text-[var(--danger)] font-medium">
                {error}
              </div>
            )}

            <Button type="submit" variant="brand" size="lg" loading={loading} className="w-full">
              Verify Email <CheckCircle2 className="w-4 h-4" />
            </Button>

            <button
              type="button"
              onClick={async () => {
                const res = await apiRequest("/api/auth/resend-otp", {
                  method: "POST",
                  allowMock: false,
                  body: { email: form.email.trim() },
                }).catch(() => null);
                if (res?.dev_otp_hint) setDevOtpHint(String(res.dev_otp_hint));
                notify("Resent OTP.", "info");
              }}
              className="w-full text-xs text-[var(--accent)] hover:underline inline-flex items-center justify-center gap-1 cursor-pointer"
            >
              <RotateCw className="w-3 h-3" /> Resend verification code
            </button>
          </form>
        )}

        {step === 2 && (
          <form onSubmit={handleSavePreferences} className="space-y-4">
            <div>
              <h1 className="font-display text-2xl font-bold text-[var(--ink)]">Location &amp; Language Setup</h1>
              <p className="text-xs text-[var(--ink-soft)] mt-1">
                Personalise English coaching with your Indian State &amp; optional Sarvam AI regional bridge.
              </p>
            </div>

            <Select
              id="reg-state"
              label="Indian State / Union Territory"
              value={locale.state}
              onChange={(e) => {
                const nextState = e.target.value;
                setLocale({
                  ...locale,
                  state: nextState,
                  language: getStateDefaultLanguage(nextState),
                });
              }}
            >
              {INDIAN_STATES.map((st) => (
                <option key={st} value={st}>{st}</option>
              ))}
            </Select>

            <div>
              <div className="text-xs font-medium text-[var(--ink)] mb-1.5">English Coaching Mode</div>
              <div className="grid grid-cols-2 gap-2.5">
                {[
                  { id: "regional_bridge", label: "Via Regional Language" },
                  { id: "direct_english", label: "Learn English Directly" },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setLocale({ ...locale, learning_mode: opt.id })}
                    className={`py-2.5 px-3 rounded-[var(--radius-md)] border text-xs font-semibold cursor-pointer ${
                      locale.learning_mode === opt.id
                        ? "bg-[var(--accent-soft)] border-[var(--accent)] text-[var(--accent)]"
                        : "bg-[var(--paper)] border-[var(--line)] text-[var(--ink-soft)]"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            {locale.learning_mode === "regional_bridge" && (
              <Select
                id="reg-lang"
                label="Bridge Language (Sarvam AI)"
                value={locale.language}
                onChange={(e) => setLocale({ ...locale, language: e.target.value })}
              >
                {SARVAM_LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.label} ({l.nativeLabel})
                  </option>
                ))}
              </Select>
            )}

            <Button type="submit" variant="brand" size="lg" loading={loading} className="w-full">
              Finish Setup &amp; Open Workspace <ArrowRight className="w-4 h-4" />
            </Button>
          </form>
        )}
      </div>
    </div>
  );
}

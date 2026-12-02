"use client";

import { useState, Suspense } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ShieldCheck, ArrowRight, RotateCw } from "lucide-react";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { useApp } from "@/components/layout/AppProvider";
import { apiRequest } from "@/lib/apiRequest";
import { Input, PasswordInput } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";

function LoginInner() {
  const router = useRouter();
  const params = useSearchParams();
  const expired = params.get("expired") === "1";

  const { updateUserSession, notify } = useApp();
  const [step, setStep] = useState("credentials");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [devOtpHint, setDevOtpHint] = useState("");
  const [userSha, setUserSha] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    if (!email.trim() || !password) {
      setError("Please enter both email and password.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await apiRequest("/api/auth/login", {
        method: "POST",
        allowMock: false,
        body: { email: email.trim(), password },
      });
      setUserSha(res.user_sha_key || "");
      if (res.dev_otp_hint) setDevOtpHint(String(res.dev_otp_hint));
      setStep("otp");
      notify("Verification code dispatched.", "success");
    } catch (err) {
      setError(err?.message || "Invalid email or password.");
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
          email: email.trim(),
          otp: otp.trim(),
          user_sha_key: userSha,
          send_welcome: false,
        },
      });
      const sessionUser = {
        user_id: res.user_id,
        email: res.email,
        name: res.name,
        user_sha_key: res.user_sha_key || userSha,
        role: res.role || "student",
        active_pack: res.active_pack || "placement_engineering",
      };
      updateUserSession(sessionUser, res.user_sha_key || userSha, sessionUser.role);
      notify("Signed in successfully.", "success");
      router.push("/dashboard");
    } catch (err) {
      setError(err?.message || "Verification code did not match.");
    } finally {
      setLoading(false);
    }
  }

  async function handleResend() {
    setError("");
    try {
      const res = await apiRequest("/api/auth/resend-otp", {
        method: "POST",
        allowMock: false,
        body: { email: email.trim() },
      });
      if (res?.dev_otp_hint) setDevOtpHint(String(res.dev_otp_hint));
      notify("Fresh OTP sent.", "info");
    } catch (err) {
      setError(err?.message || "Could not resend OTP.");
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 py-12 bg-[var(--paper)]">
      <div className="mb-6">
        <Link href="/"><VidhwanLogo size={38} /></Link>
      </div>

      <div className="surface w-full max-w-md p-6 sm:p-8 shadow-sm">
        {expired && (
          <div className="mb-4">
            <Badge tone="warning" showIcon>Your previous session expired. Sign in again to continue.</Badge>
          </div>
        )}

        {step === "credentials" ? (
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <h1 className="font-display text-2xl font-bold text-[var(--ink)]">Welcome back</h1>
              <p className="text-xs text-[var(--ink-soft)] mt-1">
                Sign in with your verified Vidhwan account.
              </p>
            </div>

            <Input
              id="login-email"
              type="email"
              label="Email address"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />

            <div>
              <PasswordInput
                id="login-password"
                label="Password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
              />
              <div className="flex justify-end mt-1.5">
                <Link href="/forgot-password" className="text-xs text-[var(--accent)] hover:underline">
                  Forgot password?
                </Link>
              </div>
            </div>

            {error && (
              <div role="alert" className="p-3 rounded-[var(--radius-md)] bg-[var(--danger-soft)] text-xs text-[var(--danger)] font-medium">
                {error}
              </div>
            )}

            <Button type="submit" variant="brand" size="lg" loading={loading} className="w-full">
              Continue with OTP <ArrowRight className="w-4 h-4" />
            </Button>

            <p className="text-xs text-center text-[var(--ink-soft)] pt-1">
              Don&apos;t have an account?{" "}
              <Link href="/register" className="font-semibold text-[var(--accent)] hover:underline">
                Create account
              </Link>
            </p>
          </form>
        ) : (
          <form onSubmit={handleVerifyOtp} className="space-y-4">
            <div className="flex items-center gap-2 text-xs font-medium text-[var(--signal)]">
              <ShieldCheck className="w-4 h-4" /> Two-step email verification
            </div>
            <div>
              <h1 className="font-display text-2xl font-bold text-[var(--ink)]">Enter verification code</h1>
              <p className="text-xs text-[var(--ink-soft)] mt-1">
                Sent to <strong className="text-[var(--ink)]">{email}</strong>
              </p>
            </div>

            {devOtpHint && (
              <div className="p-3 rounded-[var(--radius-md)] bg-[var(--accent-soft)] text-xs text-[var(--accent)]">
                Local SMTP hint — use OTP code: <strong className="font-mono text-sm">{devOtpHint}</strong>
              </div>
            )}

            <Input
              id="login-otp"
              label="6-Digit OTP"
              value={otp}
              onChange={(e) => setOtp(e.target.value)}
              maxLength={6}
              required
              placeholder="000000"
              className="tracking-widest"
            />

            {error && (
              <div role="alert" className="p-3 rounded-[var(--radius-md)] bg-[var(--danger-soft)] text-xs text-[var(--danger)] font-medium">
                {error}
              </div>
            )}

            <Button type="submit" variant="brand" size="lg" loading={loading} className="w-full">
              Verify &amp; Enter Workspace
            </Button>

            <div className="flex items-center justify-between text-xs">
              <button
                type="button"
                onClick={() => setStep("credentials")}
                className="text-[var(--ink-soft)] hover:text-[var(--ink)] cursor-pointer"
              >
                ← Change email
              </button>
              <button
                type="button"
                onClick={handleResend}
                className="inline-flex items-center gap-1 text-[var(--accent)] hover:underline cursor-pointer"
              >
                <RotateCw className="w-3 h-3" /> Resend OTP
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[var(--paper)]" />}>
      <LoginInner />
    </Suspense>
  );
}

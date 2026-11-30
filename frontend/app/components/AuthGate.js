"use client";

import { useState } from "react";
import { useA11y } from "./AccessibilityProvider";

export default function AuthGate({ session, onSessionChange }) {
  const { announce } = useA11y();
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState("register"); // register | login | otp
  const [authOrigin, setAuthOrigin] = useState("register");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [pendingUser, setPendingUser] = useState(null);
  const [busy, setBusy] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const [errMsg, setErrMsg] = useState("");
  const [previewUrl, setPreviewUrl] = useState("");
  const [devOtpHint, setDevOtpHint] = useState("");
  const [shaCheckResult, setShaCheckResult] = useState(null);

  const handleRegisterOrLogin = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrMsg("");
    setStatusMsg("");
    setPreviewUrl("");
    setDevOtpHint("");
    try {
      const endpoint = mode === "register" ? "/api/auth/register" : "/api/auth/login";
      const payload = mode === "register" ? { name, email, password } : { email, password };
      const resp = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Authentication failed");

      setPendingUser(data);
      setAuthOrigin(mode);
      setMode("otp");
      setPreviewUrl(data.mail_preview_url || "");
      setDevOtpHint(data.dev_otp_hint || "");
      const msg = `Nodemailer bot sent a personalized ${mode} code to ${data.name} (${data.email}) via ${data.mail_mode}.`;
      setStatusMsg(msg);
      announce(msg);
    } catch (err) {
      setErrMsg(err.message);
      announce(`Error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  };

  const handleResendOtp = async () => {
    if (!pendingUser?.email) return;
    setBusy(true);
    setErrMsg("");
    try {
      const resp = await fetch("/api/auth/resend-otp", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: pendingUser.email }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Resend failed");
      setPendingUser(data);
      setPreviewUrl(data.mail_preview_url || "");
      setDevOtpHint(data.dev_otp_hint || "");
      const msg = `Resent OTP to ${data.name} (${data.email}) via ${data.mail_mode}.`;
      setStatusMsg(msg);
      announce(msg);
    } catch (err) {
      setErrMsg(err.message);
      announce(`Error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    if (!pendingUser) return;
    setBusy(true);
    setErrMsg("");
    try {
      const resp = await fetch("/api/auth/verify-otp", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: pendingUser.email,
          otp,
          user_sha_key: pendingUser.user_sha_key,
          send_welcome: authOrigin === "register",
        }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "OTP verification failed");

      onSessionChange({
        user_id: data.user_id,
        email: data.email,
        name: data.name,
        user_sha_key: data.user_sha_key,
        authorized: true,
      });
      const welcomeNote = data.welcome_mail_mode
        ? ` Welcome email sent (${data.welcome_mail_mode}).`
        : "";
      setStatusMsg(`Verified! Logged in as ${data.name} with SHA-256 protected user ID.${welcomeNote}`);
      announce(`Account verified and logged in as ${data.name}.`);
      setOpen(false);
      setOtp("");
    } catch (err) {
      setErrMsg(err.message);
      announce(`Error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  };

  const runShaGateTest = async (tamper = false) => {
    if (!session) return;
    setShaCheckResult(null);
    const keyToTest = tamper ? "f".repeat(64) : session.user_sha_key;
    const resp = await fetch("/api/auth/verify-session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: session.user_id, user_sha_key: keyToTest }),
    });
    const data = await resp.json();
    const result = { ok: resp.ok, status: resp.status, detail: data.detail || "Authorized", tamper };
    setShaCheckResult(result);
    announce(
      resp.ok
        ? "SHA-256 gate passed: user ID matches stored key."
        : `SHA-256 gate blocked access (${resp.status}): ${result.detail}`
    );
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        {session ? (
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="rounded-lg border border-emerald-700 bg-emerald-950/60 px-2.5 py-1 text-emerald-300">
              Verified: <strong>{session.name}</strong> · SHA: <code>{session.user_sha_key.slice(0, 10)}...</code>
            </span>
            <button
              type="button"
              onClick={() => runShaGateTest(false)}
              className="rounded-lg bg-emerald-700 hover:bg-emerald-600 px-2.5 py-1 font-medium text-white"
            >
              Test Valid SHA
            </button>
            <button
              type="button"
              onClick={() => runShaGateTest(true)}
              className="rounded-lg bg-amber-700 hover:bg-amber-600 px-2.5 py-1 font-medium text-white"
            >
              Test Tampered SHA
            </button>
            <button
              type="button"
              onClick={() => {
                onSessionChange(null);
                setShaCheckResult(null);
                announce("Signed out.");
              }}
              className="rounded-lg bg-slate-800 hover:bg-slate-700 px-2.5 py-1 text-slate-300"
            >
              Sign Out
            </button>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => setOpen((v) => !v)}
            className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white"
          >
            {open ? "Close Auth Panel" : "Sign Up / Login (Nodemailer + SHA)"}
          </button>
        )}
      </div>

      {shaCheckResult && (
        <div
          role="alert"
          className={`rounded-lg border px-3 py-2 text-xs font-medium ${
            shaCheckResult.ok
              ? "border-emerald-700 bg-emerald-950/60 text-emerald-300"
              : "border-rose-700 bg-rose-950/60 text-rose-300"
          }`}
        >
          {shaCheckResult.tamper ? "[Tamper Test] " : "[Valid Key Test] "}
          HTTP {shaCheckResult.status}: {shaCheckResult.detail}
        </div>
      )}

      {open && !session && (
        <div
          role="dialog"
          aria-label="Account Creation and Login"
          className="rounded-xl border border-slate-700 bg-slate-900 p-4 space-y-3 text-xs max-w-md"
        >
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setErrMsg("");
              }}
              className={`rounded px-3 py-1 font-semibold ${
                mode === "register" ? "bg-indigo-500 text-white" : "bg-slate-800 text-slate-300"
              }`}
            >
              Create Account
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setErrMsg("");
              }}
              className={`rounded px-3 py-1 font-semibold ${
                mode === "login" ? "bg-indigo-500 text-white" : "bg-slate-800 text-slate-300"
              }`}
            >
              Login
            </button>
          </div>

          {mode !== "otp" ? (
            <form onSubmit={handleRegisterOrLogin} className="space-y-2.5">
              {mode === "register" && (
                <div>
                  <label htmlFor="auth-name" className="block text-slate-400 mb-1">
                    Full Name
                  </label>
                  <input
                    id="auth-name"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Shashank S"
                    className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white"
                  />
                </div>
              )}
              <div>
                <label htmlFor="auth-email" className="block text-slate-400 mb-1">
                  Email Address
                </label>
                <input
                  id="auth-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="learner@example.com"
                  className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label htmlFor="auth-pw" className="block text-slate-400 mb-1">
                  Password (min 6 chars)
                </label>
                <input
                  id="auth-pw"
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white"
                />
              </div>
              <button
                type="submit"
                disabled={busy}
                className="w-full rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 py-2 font-semibold text-white"
              >
                {busy
                  ? "Sending Nodemailer OTP..."
                  : mode === "register"
                  ? "Register & Send Email OTP"
                  : "Login & Send Email OTP"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleVerifyOtp} className="space-y-2.5">
              <p className="text-slate-300">
                Enter the 6-digit OTP sent to <strong>{pendingUser?.email}</strong>.
              </p>
              {devOtpHint && (
                <div className="rounded bg-indigo-950/70 border border-indigo-700 p-2 text-indigo-200">
                  Test OTP Preview: <strong>{devOtpHint}</strong>
                  {previewUrl && (
                    <div>
                      <a
                        href={previewUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="underline text-amber-300"
                      >
                        Open Nodemailer Email Preview
                      </a>
                    </div>
                  )}
                </div>
              )}
              <input
                aria-label="6-digit OTP code"
                required
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                placeholder="Enter 6-digit OTP"
                className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white tracking-widest"
              />
              <div className="flex gap-2">
                <button
                  type="submit"
                  disabled={busy}
                  className="flex-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 py-2 font-semibold text-white"
                >
                  {busy ? "Verifying SHA & OTP..." : "Verify OTP & Unlock"}
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={handleResendOtp}
                  className="rounded-lg bg-slate-800 hover:bg-slate-700 px-3 py-2 font-medium text-slate-200"
                >
                  Resend OTP
                </button>
              </div>
            </form>
          )}

          {statusMsg && <div className="text-emerald-300">{statusMsg}</div>}
          {errMsg && (
            <div role="alert" className="text-rose-300 font-medium">
              {errMsg}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

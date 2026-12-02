"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { apiRequest } from "@/lib/apiRequest";
import { useApp } from "@/components/layout/AppProvider";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";

export default function VerifyEmailPage() {
  const router = useRouter();
  const { updateUserSession, notify } = useApp();
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleVerify(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await apiRequest("/api/auth/verify-otp", {
        method: "POST",
        allowMock: false,
        body: { email: email.trim(), otp: otp.trim(), send_welcome: false },
      });
      const verifiedRole = res.role || "student";
      updateUserSession(
        {
          user_id: res.user_id,
          email: res.email,
          name: res.name,
          user_sha_key: res.user_sha_key,
          role: verifiedRole,
          active_pack: res.active_pack || "placement_engineering",
        },
        res.user_sha_key,
        verifiedRole
      );
      notify("Email verified!", "success");
      router.push("/dashboard");
    } catch (err) {
      setError(err?.message || "Invalid or expired OTP.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 py-12 bg-[var(--paper)]">
      <div className="mb-6">
        <Link href="/"><VidhwanLogo size={38} /></Link>
      </div>
      <form onSubmit={handleVerify} className="surface w-full max-w-md p-6 sm:p-8 space-y-4">
        <h1 className="font-display text-2xl font-bold text-[var(--ink)]">Email verification</h1>
        <p className="text-xs text-[var(--ink-soft)]">Enter your account email and 6-digit OTP code.</p>
        <Input id="ve-email" type="email" required label="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <Input id="ve-otp" required maxLength={6} label="Verification Code" value={otp} onChange={(e) => setOtp(e.target.value)} />
        {error && <div className="p-3 rounded-[var(--radius-md)] bg-[var(--danger-soft)] text-xs text-[var(--danger)]">{error}</div>}
        <Button type="submit" variant="brand" loading={loading} className="w-full">Verify Email</Button>
      </form>
    </div>
  );
}

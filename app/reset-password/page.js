"use client";

import { useState } from "react";
import Link from "next/link";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { PasswordInput } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";

export default function ResetPasswordPage() {
  const [pwd, setPwd] = useState("");
  const [confirm, setConfirm] = useState("");
  const [status, setStatus] = useState("");

  function handleReset(e) {
    e.preventDefault();
    if (pwd.length < 6) {
      setStatus("mismatch:Password must be at least 6 characters.");
      return;
    }
    if (pwd !== confirm) {
      setStatus("mismatch:Passwords do not match.");
      return;
    }
    setStatus("boundary:Ready for POST /api/auth/reset-password backend endpoint.");
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 py-12 bg-[var(--paper)]">
      <div className="mb-6">
        <Link href="/"><VidhwanLogo size={38} /></Link>
      </div>
      <form onSubmit={handleReset} className="surface w-full max-w-md p-6 sm:p-8 space-y-4">
        <h1 className="font-display text-2xl font-bold text-[var(--ink)]">Choose a new password</h1>
        <PasswordInput id="rp-1" label="New Password" required value={pwd} onChange={(e) => setPwd(e.target.value)} />
        <PasswordInput id="rp-2" label="Confirm Password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} />

        {status.startsWith("mismatch:") && (
          <div className="p-3 rounded-[var(--radius-md)] bg-[var(--danger-soft)] text-xs text-[var(--danger)]">
            {status.replace("mismatch:", "")}
          </div>
        )}
        {status.startsWith("boundary:") && (
          <div className="p-3 rounded-[var(--radius-md)] bg-[var(--paper)] border border-[var(--line)] text-xs text-[var(--ink-soft)] space-y-1.5">
            <Badge tone="warning" showIcon>Backend Endpoint Required</Badge>
            <p>{status.replace("boundary:", "")}</p>
          </div>
        )}

        <Button type="submit" variant="brand" className="w-full">Update Password</Button>
        <div className="text-center">
          <Link href="/login" className="text-xs text-[var(--accent)] hover:underline">Back to Sign In</Link>
        </div>
      </form>
    </div>
  );
}

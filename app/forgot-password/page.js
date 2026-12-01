"use client";

import { useState } from "react";
import Link from "next/link";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);

  function handleSubmit(e) {
    e.preventDefault();
    setSubmitted(true);
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 py-12 bg-[var(--paper)]">
      <div className="mb-6">
        <Link href="/"><VidhwanLogo size={38} /></Link>
      </div>
      <div className="surface w-full max-w-md p-6 sm:p-8 space-y-4">
        <h1 className="font-display text-2xl font-bold text-[var(--ink)]">Reset your password</h1>
        <p className="text-xs text-[var(--ink-soft)]">
          Enter your registered email address to request a reset link.
        </p>

        {submitted ? (
          <div className="space-y-3">
            <Badge tone="warning" showIcon>Backend Dependency Boundary</Badge>
            <p className="text-xs text-[var(--ink-soft)] leading-relaxed">
              The FastAPI backend currently exposes OTP sign-in (<code className="font-mono">/api/auth/login</code>) and resend-OTP without a standalone <code className="font-mono">/api/auth/forgot-password</code> endpoint yet. Use OTP sign-in or register a new workspace below.
            </p>
            <div className="flex gap-2">
              <Link href="/login"><Button variant="brand" size="sm">Sign in with OTP</Button></Link>
              <Link href="/reset-password"><Button variant="secondary" size="sm">Preview Reset Form</Button></Link>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              id="fp-email"
              type="email"
              required
              label="Account Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
            <Button type="submit" variant="brand" className="w-full">Send Reset Request</Button>
          </form>
        )}

        <div className="pt-2 text-center">
          <Link href="/login" className="text-xs text-[var(--accent)] hover:underline">
            ← Back to Sign In
          </Link>
        </div>
      </div>
    </div>
  );
}

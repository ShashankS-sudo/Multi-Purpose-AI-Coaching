"use client";

import Link from "next/link";
import { Lock, ArrowRight, UserPlus, Sparkles, Code2, Target, Compass } from "lucide-react";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";

const UNLOCKED_MODULES = [
  { icon: Target, label: "Live readiness & topic mastery saved to your profile" },
  { icon: Compass, label: "Adaptive learning plan, Aptitude drills & School revision" },
  { icon: Code2, label: "Coding sandbox, Interview practice & Resume review" },
  { icon: Sparkles, label: "Multilingual Vidhwan AI Coach in English, Hindi & Kannada" },
];

export default function LoginGate({ featureName = "this workspace" }) {
  return (
    <div className="min-h-[68vh] flex items-center justify-center py-8">
      <div className="surface-strong max-w-lg w-full p-6 sm:p-8 space-y-6">
        <div className="flex items-center justify-between gap-3">
          <VidhwanLogo size={28} />
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold px-2.5 py-1 border border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]">
            <Lock className="w-3 h-3" /> (Sign in required)
          </span>
        </div>

        <div className="space-y-2">
          <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-[var(--ink)]">
            Sign in to access {featureName}
          </h1>
          <p className="text-sm text-[var(--ink-soft)] leading-relaxed">
            Log in or create a Vidhwan account to unlock workspace features, save every attempt to your profile, and track real progress without sample data.
          </p>
        </div>

        <ul className="space-y-2.5 pt-2 border-t border-[var(--ink)]">
          {UNLOCKED_MODULES.map((item) => {
            const Icon = item.icon;
            return (
              <li key={item.label} className="flex items-start gap-2.5 text-xs sm:text-sm text-[var(--ink-soft)] pt-1.5">
                <Icon className="w-4 h-4 shrink-0 text-[var(--accent)] mt-0.5" />
                <span>{item.label}</span>
              </li>
            );
          })}
        </ul>

        <div className="flex flex-wrap items-center gap-3 pt-2">
          <Link
            href="/login"
            className="btn-wipe inline-flex items-center justify-center gap-2 h-10 px-5 bg-[var(--ink)] text-white text-sm font-semibold"
          >
            <span className="inline-flex items-center gap-2">Sign in <ArrowRight className="w-4 h-4" /></span>
          </Link>
          <Link
            href="/register"
            className="inline-flex items-center justify-center gap-2 h-10 px-4 border border-[var(--ink)] bg-white hover:bg-[var(--accent-soft)] text-[var(--ink)] text-sm font-semibold transition-colors"
          >
            <UserPlus className="w-4 h-4" /> Create account
          </Link>
        </div>
      </div>
    </div>
  );
}

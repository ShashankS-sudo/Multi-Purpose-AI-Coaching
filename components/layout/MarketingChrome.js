"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowRight } from "lucide-react";
import { VidhwanLogo } from "@/components/brand/VidhwanLogo";
import { useApp } from "./AppProvider";
import { Button } from "@/components/ui/Button";

const PUBLIC_LINKS = [
  { href: "/overview", label: "Platform" },
  { href: "/learning-packs", label: "Learning Packs" },
  { href: "/features", label: "Features" },
  { href: "/about", label: "About" },
  { href: "/contact", label: "Contact" },
];

export function MarketingNav({ darkHero = false }) {
  const pathname = usePathname();
  const { isAuthenticated, user } = useApp();

  return (
    <>
      <header
        className="fixed top-0 left-0 right-0 z-40 border-b backdrop-blur-xl backdrop-saturate-150"
        style={{
          backgroundColor: darkHero ? "rgba(19, 38, 61, 0.72)" : "rgba(241, 245, 249, 0.74)",
          borderColor: darkHero ? "rgba(255,255,255,0.18)" : "var(--ink)",
        }}
      >
        <div className="max-w-[1440px] mx-auto px-4 sm:px-7 h-14 flex items-center justify-between gap-4">
          <Link href="/" className="shrink-0 focus-ring inline-flex items-center">
            <VidhwanLogo theme={darkHero ? "dark" : "light"} size={30} />
          </Link>

          <nav className="hidden md:flex items-center gap-4 lg:gap-6" aria-label="Primary navigation">
            {PUBLIC_LINKS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={`text-xs font-medium px-2 py-1 transition-colors ${
                    darkHero
                      ? active
                        ? "bg-white text-[var(--ink)] font-semibold"
                        : "text-slate-200 u-anim hover:text-white"
                      : active
                      ? "bg-[var(--ink)] text-white font-semibold"
                      : "text-[var(--ink)] u-anim"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
            <Link
              href="/dashboard"
              className={`text-xs font-medium px-2 py-1 u-anim ${
                darkHero ? "text-slate-200 hover:text-white" : "text-[var(--ink)]"
              }`}
            >
              (Workspace)
            </Link>
          </nav>

          <div className="flex items-center gap-2 sm:gap-3">
            {isAuthenticated ? (
              <Link href="/dashboard">
                <Button variant={darkHero ? "brand" : "primary"} size="sm">
                  <span className="hidden sm:inline">Workspace ({user?.name?.split(" ")[0] || "Learner"})</span>
                  <span className="sm:hidden">Workspace</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Button>
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className={`text-xs font-medium px-2 py-1 u-anim ${
                    darkHero ? "text-slate-200" : "text-[var(--ink)]"
                  }`}
                >
                  (Sign in)
                </Link>
                <Link href="/register">
                  <Button variant={darkHero ? "brand" : "primary"} size="sm">
                    Get Started <ArrowRight className="w-3.5 h-3.5" />
                  </Button>
                </Link>
              </>
            )}
          </div>
        </div>

        {/* Always-visible scrollable public nav strip on mobile */}
        <nav
          aria-label="Mobile public navigation"
          className="md:hidden border-t px-4 h-10 flex items-center gap-2 overflow-x-auto no-scrollbar"
          style={{
            borderColor: darkHero ? "rgba(255,255,255,0.14)" : "var(--line)",
          }}
        >
          {[...PUBLIC_LINKS, { href: "/dashboard", label: "(Workspace)" }].map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-2 py-0.5 text-xs font-medium whitespace-nowrap shrink-0 ${
                  darkHero
                    ? active
                      ? "bg-white text-[var(--ink)]"
                      : "text-slate-200"
                    : active
                    ? "bg-[var(--ink)] text-white"
                    : "text-[var(--ink)]"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
      </header>
      {!darkHero && <div className="h-24 md:h-14 shrink-0" aria-hidden="true" />}
    </>
  );
}

export function MarketingFooter() {
  return (
    <footer style={{ background: "var(--ink)", color: "#F1F5F9" }} className="border-t border-[var(--ink)]">
      <div className="max-w-[1440px] mx-auto px-4 sm:px-7 py-14 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
        <div>
          <VidhwanLogo theme="dark" size={32} />
          <p className="text-xs text-[#B9C7D2] mt-4 leading-relaxed max-w-xs">
            Structured Swiss-grid learning, isolated code sandboxes, and minor-safe AI coaching by Vidhwan Labs.
          </p>
        </div>

        <div className="space-y-2.5">
          <h3 className="text-xs font-semibold text-[#A4B8C5]">(Platform)</h3>
          <ul className="space-y-2 text-xs text-white">
            <li><Link href="/overview" className="u-anim">Platform Overview</Link></li>
            <li><Link href="/learning-packs" className="u-anim">Learning Packs</Link></li>
            <li><Link href="/features" className="u-anim">Features</Link></li>
            <li><Link href="/dashboard" className="u-anim">Student Workspace</Link></li>
          </ul>
        </div>

        <div className="space-y-2.5">
          <h3 className="text-xs font-semibold text-[#A4B8C5]">(Company)</h3>
          <ul className="space-y-2 text-xs text-white">
            <li><Link href="/about" className="u-anim">About Vidhwan</Link></li>
            <li><Link href="/contact" className="u-anim">Contact</Link></li>
            <li><Link href="/coach" className="u-anim">AI Coach</Link></li>
            <li><Link href="/admin" className="u-anim">Institutional Console</Link></li>
          </ul>
        </div>

        <div className="space-y-2.5">
          <h3 className="text-xs font-semibold text-[#A4B8C5]">(Legal &amp; Access)</h3>
          <ul className="space-y-2 text-xs text-white">
            <li><Link href="/privacy" className="u-anim">Privacy Policy (DPDP 2023)</Link></li>
            <li><Link href="/terms" className="u-anim">Terms of Service</Link></li>
            <li><Link href="/login" className="u-anim">Sign In</Link></li>
            <li><Link href="/register" className="u-anim">Create Account</Link></li>
          </ul>
        </div>
      </div>

      <div className="border-t border-white/15 px-4 sm:px-7 py-4">
        <div className="max-w-[1440px] mx-auto flex flex-wrap items-center justify-between gap-2 text-xs text-[#A4B8C5] tnum">
          <span>© 2026 Vidhwan Labs · Live PostgreSQL Telemetry</span>
          <span>PLACEMENT · SCHOOL REVISION · ADULT ENGLISH</span>
        </div>
      </div>

      {/* 4-Track Color Staircase Rule matching sample/index.html */}
      <div className="grid grid-cols-4 h-2 w-full" aria-hidden="true">
        <div style={{ background: "#2876B9" }} />
        <div style={{ background: "#159C87" }} />
        <div style={{ background: "#4A6FA0" }} />
        <div style={{ background: "#5FA8A0" }} />
      </div>
    </footer>
  );
}

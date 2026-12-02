"use client";

import { useEffect, useState } from "react";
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

export function MarketingNav({ darkHero = false, flushTop = false }) {
  const pathname = usePathname();
  const { isAuthenticated, user } = useApp();
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const firstName = user?.name?.split(" ")[0] || "Learner";

  return (
    <>
      <header
        className={`fixed top-0 left-0 right-0 z-40 border-b backdrop-blur-xl backdrop-saturate-150 transition-shadow duration-200 ${
          scrolled ? "shadow-[0_4px_20px_rgba(19,38,61,0.06)]" : ""
        }`}
        style={{
          backgroundColor: darkHero ? "rgba(19, 38, 61, 0.78)" : "rgba(241, 245, 249, 0.84)",
          borderColor: darkHero ? "rgba(255,255,255,0.18)" : "var(--ink)",
        }}
      >
        <div className="max-w-[1440px] mx-auto px-3 sm:px-7 h-14 flex items-center justify-between gap-2 sm:gap-4 min-w-0">
          <div className="flex items-center gap-3 sm:gap-5 min-w-0 shrink">
            <Link
              href="/"
              className="shrink-0 focus-ring inline-flex items-center py-1"
              aria-label="Vidwan Labs home"
            >
              <VidhwanLogo theme={darkHero ? "dark" : "light"} size={28} />
            </Link>
          </div>

          <nav
            className="hidden md:flex items-center gap-1 lg:gap-2"
            aria-label="Primary navigation"
          >
            {PUBLIC_LINKS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={`text-xs font-medium px-2.5 py-1.5 transition-colors ${
                    darkHero
                      ? active
                        ? "bg-white text-[var(--ink)] font-semibold"
                        : "text-slate-200 hover:text-white u-anim"
                      : active
                      ? "bg-[var(--ink)] text-white font-semibold"
                      : "text-[var(--ink)] hover:text-[var(--accent)] u-anim"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
            <Link
              href="/dashboard"
              aria-current={pathname === "/dashboard" ? "page" : undefined}
              className={`text-xs font-medium px-2.5 py-1.5 transition-colors ${
                darkHero ? "text-slate-200 hover:text-white u-anim" : "text-[var(--ink)] hover:text-[var(--accent)] u-anim"
              }`}
            >
              Workspace
            </Link>
          </nav>

          <div className="flex items-center gap-2 sm:gap-3 shrink-0">
            {isAuthenticated ? (
              <Link href="/dashboard">
                <Button variant={darkHero ? "brand" : "primary"} size="sm">
                  <span className="hidden sm:inline">Workspace ({firstName})</span>
                  <span className="sm:hidden">Workspace</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Button>
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className={`text-xs font-medium px-2.5 py-1.5 u-anim transition-colors ${
                    darkHero ? "text-slate-200 hover:text-white" : "text-[var(--ink)] hover:text-[var(--accent)]"
                  }`}
                >
                  Sign in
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

        {/* Always-visible scrollable public nav rail on mobile */}
        <nav
          aria-label="Mobile public navigation"
          className="md:hidden border-t px-4 h-10 flex items-center gap-1.5 overflow-x-auto no-scrollbar"
          style={{
            borderColor: darkHero ? "rgba(255,255,255,0.14)" : "var(--line)",
          }}
        >
          {[...PUBLIC_LINKS, { href: "/dashboard", label: "Workspace" }].map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={`px-2.5 py-1 text-xs font-medium whitespace-nowrap shrink-0 transition-colors ${
                  darkHero
                    ? active
                      ? "bg-white text-[var(--ink)] font-semibold"
                      : "text-slate-200"
                    : active
                    ? "bg-[var(--ink)] text-white font-semibold"
                    : "text-[var(--ink)] hover:bg-white/70"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
      </header>
      {!darkHero && !flushTop && <div className="h-24 md:h-14 shrink-0" aria-hidden="true" />}
    </>
  );
}

export function MarketingFooter() {
  return (
    <footer
      style={{ background: "var(--ink)", color: "#F1F5F9" }}
      className="border-t border-[var(--ink)]"
    >
      <div className="max-w-[1440px] mx-auto px-4 sm:px-7 py-14 sm:py-16 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-12 gap-y-10 gap-x-8">
        <div className="sm:col-span-2 lg:col-span-5 space-y-4">
          <VidhwanLogo theme="dark" size={32} />
          <p className="text-xs sm:text-sm text-[#B9C7D2] leading-relaxed max-w-sm">
            Structured practice, guided coding labs, multilingual coaching, and learner-safe study paths built by Vidwan Labs.
          </p>
        </div>

        <div className="lg:col-span-2 space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#A4B8C5]">Platform</h3>
          <ul className="space-y-2.5 text-xs text-white">
            <li><Link href="/overview" className="u-anim">Platform Overview</Link></li>
            <li><Link href="/learning-packs" className="u-anim">Learning Packs</Link></li>
            <li><Link href="/features" className="u-anim">Features</Link></li>
            <li><Link href="/dashboard" className="u-anim">Student Workspace</Link></li>
          </ul>
        </div>

        <div className="lg:col-span-2 space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#A4B8C5]">Company</h3>
          <ul className="space-y-2.5 text-xs text-white">
            <li><Link href="/about" className="u-anim">About Vidwan</Link></li>
            <li><Link href="/contact" className="u-anim">Contact</Link></li>
            <li><Link href="/coach" className="u-anim">AI Coach</Link></li>
            <li><Link href="/admin" className="u-anim">Institutional Console</Link></li>
          </ul>
        </div>

        <div className="lg:col-span-3 space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#A4B8C5]">Legal &amp; Access</h3>
          <ul className="space-y-2.5 text-xs text-white">
            <li><Link href="/privacy" className="u-anim">Privacy Policy</Link></li>
            <li><Link href="/terms" className="u-anim">Terms of Service</Link></li>
            <li><Link href="/login" className="u-anim">Sign In</Link></li>
            <li><Link href="/register" className="u-anim">Create Account</Link></li>
          </ul>
        </div>
      </div>

      <div className="border-t border-white/15 px-4 sm:px-7 py-4">
        <div className="max-w-[1440px] mx-auto flex flex-wrap items-center justify-between gap-2 text-xs text-[#A4B8C5]">
          <span>Vidwan Labs · Structured Learning &amp; AI Coaching</span>
          <span>Placement Engineering · School Revision · Adult English</span>
        </div>
      </div>

      {/* Preserved 4-Track Color Staircase Rule */}
      <div className="grid grid-cols-4 h-2.5 w-full" aria-hidden="true">
        <div style={{ background: "var(--pack-placement)" }} />
        <div style={{ background: "var(--pack-school)" }} />
        <div style={{ background: "var(--pack-english)" }} />
        <div style={{ background: "var(--pack-wellbeing)" }} />
      </div>
    </footer>
  );
}

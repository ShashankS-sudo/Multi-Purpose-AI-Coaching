"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X, ArrowRight } from "lucide-react";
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
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      <header
        className="fixed top-0 left-0 right-0 z-40 border-b backdrop-blur-xl backdrop-saturate-150"
        style={{
          backgroundColor: darkHero ? "rgba(20, 45, 67, 0.58)" : "rgba(255, 255, 255, 0.62)",
          borderColor: darkHero ? "rgba(255,255,255,0.12)" : "rgba(219, 227, 234, 0.75)",
        }}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
        <Link href="/" className="shrink-0 focus-ring rounded-md">
          <VidhwanLogo theme={darkHero ? "dark" : "light"} size={34} />
        </Link>

        <nav className="hidden md:flex items-center gap-6" aria-label="Primary navigation">
          {PUBLIC_LINKS.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`text-sm font-medium transition-colors ${
                  darkHero
                    ? active
                      ? "text-[#82B7B2]"
                      : "text-slate-200 hover:text-white"
                    : active
                    ? "text-[var(--accent)]"
                    : "text-[var(--ink-soft)] hover:text-[var(--ink)]"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
          <Link
            href="/dashboard"
            className={`text-sm font-medium transition-colors ${
              darkHero ? "text-slate-300 hover:text-white" : "text-[var(--ink-soft)] hover:text-[var(--ink)]"
            }`}
          >
            Workspace
          </Link>
        </nav>

        <div className="hidden md:flex items-center gap-2.5">
          {isAuthenticated ? (
            <Link href="/dashboard">
              <Button variant="brand" size="sm">
                Open Workspace ({user?.name?.split(" ")[0] || "Learner"})
                <ArrowRight className="w-3.5 h-3.5" />
              </Button>
            </Link>
          ) : (
            <>
              <Link
                href="/login"
                className={`text-sm font-medium px-3 py-1.5 rounded-[var(--radius-md)] transition-colors ${
                  darkHero ? "text-slate-200 hover:bg-white/10" : "text-[var(--ink)] hover:bg-[var(--paper)]"
                }`}
              >
                Sign in
              </Link>
              <Link href="/register">
                <Button variant="brand" size="sm">
                  Get Started <ArrowRight className="w-3.5 h-3.5" />
                </Button>
              </Link>
            </>
          )}
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((o) => !o)}
          aria-label="Toggle navigation menu"
          aria-expanded={mobileOpen}
          className={`md:hidden p-2 rounded-md cursor-pointer ${
            darkHero ? "text-white hover:bg-white/10" : "text-[var(--ink)] hover:bg-[var(--paper)]"
          }`}
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div
          className="md:hidden border-t px-4 py-4 space-y-2"
          style={{
            backgroundColor: darkHero ? "#142D43" : "#FFFFFF",
            borderColor: darkHero ? "rgba(255,255,255,0.12)" : "var(--line)",
          }}
        >
          {PUBLIC_LINKS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={`block px-3 py-2 rounded-md text-sm font-medium ${
                darkHero ? "text-slate-200 hover:bg-white/10" : "text-[var(--ink)] hover:bg-[var(--paper)]"
              }`}
            >
              {item.label}
            </Link>
          ))}
          <Link
            href="/dashboard"
            onClick={() => setMobileOpen(false)}
            className={`block px-3 py-2 rounded-md text-sm font-medium ${
              darkHero ? "text-slate-200 hover:bg-white/10" : "text-[var(--ink)] hover:bg-[var(--paper)]"
            }`}
          >
            Student Workspace
          </Link>
          <div className="pt-2 flex gap-2">
            <Link href="/login" onClick={() => setMobileOpen(false)} className="flex-1">
              <Button variant="secondary" className="w-full">Sign in</Button>
            </Link>
            <Link href="/register" onClick={() => setMobileOpen(false)} className="flex-1">
              <Button variant="brand" className="w-full">Get Started</Button>
            </Link>
          </div>
        </div>
      )}
      </header>
      {!darkHero && <div className="h-14 shrink-0" aria-hidden="true" />}
    </>
  );
}

export function MarketingFooter() {
  return (
    <footer style={{ background: "#142D43", color: "#E2E8F0" }} className="border-t border-white/10">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-12 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
        <div>
          <VidhwanLogo theme="dark" size={32} />
          <p className="text-xs text-slate-400 mt-4 leading-relaxed max-w-xs">
            Intelligent learning, structured practice, and safety-guarded AI coaching built under one cohesive platform by Vidhwan Labs.
          </p>
        </div>

        <div className="space-y-2.5">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-white">Platform</h3>
          <ul className="space-y-2 text-xs text-slate-400">
            <li><Link href="/overview" className="hover:text-white">Platform Overview</Link></li>
            <li><Link href="/learning-packs" className="hover:text-white">Learning Packs</Link></li>
            <li><Link href="/features" className="hover:text-white">Features</Link></li>
            <li><Link href="/dashboard" className="hover:text-white">Student Workspace</Link></li>
          </ul>
        </div>

        <div className="space-y-2.5">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-white">Company</h3>
          <ul className="space-y-2 text-xs text-slate-400">
            <li><Link href="/about" className="hover:text-white">About Vidhwan</Link></li>
            <li><Link href="/contact" className="hover:text-white">Contact</Link></li>
            <li><Link href="/coach" className="hover:text-white">AI Coach</Link></li>
            <li><Link href="/admin" className="hover:text-white">Institutional Console</Link></li>
          </ul>
        </div>

        <div className="space-y-2.5">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-white">Legal &amp; Trust</h3>
          <ul className="space-y-2 text-xs text-slate-400">
            <li><Link href="/privacy" className="hover:text-white">Privacy Policy (DPDP 2023)</Link></li>
            <li><Link href="/terms" className="hover:text-white">Terms of Service</Link></li>
            <li><Link href="/login" className="hover:text-white">Sign In</Link></li>
            <li><Link href="/register" className="hover:text-white">Create Account</Link></li>
          </ul>
        </div>
      </div>

      <div className="border-t border-slate-800/80 px-4 sm:px-6 py-4">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
          <span>© 2026 Vidhwan Labs · Empowering Structured Progression.</span>
          <span>Placement · School Revision · Adult English</span>
        </div>
      </div>
    </footer>
  );
}

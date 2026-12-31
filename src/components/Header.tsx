"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import Link from "next/link";
import { ArrowDownToLine, ChevronDown, Menu, X } from "@/components/icons/VuesaxIcon";

import { TOOL_GROUPS } from "@/lib/tool-pages";
import { ThemeToggle } from "./ThemeToggle";

export function Header() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  // Lock background page scroll and close on Escape while mobile menu is open
  useEffect(() => {
    if (!mobileOpen) return;

    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setMobileOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);

    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [mobileOpen]);

  return (
    <header className="sticky top-0 z-30 border-b border-[var(--border)]/80 bg-[var(--bg)]/88 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-5xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link href="/" className="flex shrink-0 items-center gap-2.5 text-[var(--fg)] transition-opacity hover:opacity-85">
          <span className="flex h-8 w-8 items-center justify-center rounded-[10px] bg-[#6d28d9] text-[#f3e8ff] shadow-xs dark:bg-[#a78bfa] dark:text-[#140e24]">
            <ArrowDownToLine className="h-4 w-4" strokeWidth={1.8} />
          </span>
          <span className="text-[15px] font-bold tracking-tight">fastmediadownload</span>
        </Link>

        {/* Desktop platform dropdowns */}
        <nav aria-label="Primary" className="hidden items-center gap-1 text-sm md:flex">
          {TOOL_GROUPS.map((group) => (
            <div key={group.platform} className="group relative">
              <button
                type="button"
                className="inline-flex items-center gap-1 rounded-lg px-3 py-2 text-[13.5px] font-medium text-[var(--fg-muted)] transition-colors hover:bg-[var(--surface-muted)] hover:text-[var(--fg)] group-focus-within:text-[var(--fg)]"
              >
                {group.label}
                <ChevronDown className="h-3.5 w-3.5 opacity-65 transition-transform duration-150 group-hover:rotate-180 group-focus-within:rotate-180" />
              </button>
              <div className="invisible absolute left-0 top-full z-40 w-56 pt-1.5 opacity-0 transition-all duration-150 group-hover:visible group-hover:opacity-100 group-focus-within:visible group-focus-within:opacity-100">
                <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-1.5 shadow-lg shadow-black/10 dark:shadow-black/40">
                  {group.tools.map((tool) => (
                    <Link
                      key={tool.slug}
                      href={`/${tool.slug}`}
                      className="block rounded-lg px-3 py-2 text-[13px] font-medium text-[var(--fg-muted)] transition-colors hover:bg-[var(--surface-2)] hover:text-[var(--fg)]"
                    >
                      {tool.navLabel}
                    </Link>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </nav>

        <div className="flex items-center gap-2.5">
          <div className="hidden md:flex">
            <ThemeToggle />
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            aria-label={mobileOpen ? "Close menu" : "Open menu"}
            aria-expanded={mobileOpen}
            className="inline-flex items-center justify-center rounded-lg border border-[var(--border)] bg-[var(--surface)] p-2 text-[var(--fg)] md:hidden"
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {/* Mobile full-screen navigation overlay rendered via portal to escape backdrop-blur stacking context */}
      {mounted && mobileOpen
        ? createPortal(
            <div
              role="dialog"
              aria-modal="true"
              aria-label="Mobile navigation"
              className="fixed inset-0 z-50 h-[100dvh] w-full bg-black/45 backdrop-blur-xs md:hidden"
              onClick={() => setMobileOpen(false)}
            >
              <div
                className="flex h-full w-full flex-col bg-[var(--surface)] text-[var(--fg)]"
                onClick={(e) => e.stopPropagation()}
              >
                {/* Sticky overlay header with brand + close button */}
                <div
                  className="flex shrink-0 items-center justify-between gap-4 border-b border-[var(--border)] px-4 sm:px-6"
                  style={{
                    paddingTop: "env(safe-area-inset-top, 0px)",
                    minHeight: "calc(4rem + env(safe-area-inset-top, 0px))",
                  }}
                >
                  <Link
                    href="/"
                    onClick={() => setMobileOpen(false)}
                    className="flex shrink-0 items-center gap-2.5 text-[var(--fg)] transition-opacity hover:opacity-85"
                  >
                    <span className="flex h-8 w-8 items-center justify-center rounded-[10px] bg-[#6d28d9] text-[#f3e8ff] shadow-xs dark:bg-[#a78bfa] dark:text-[#140e24]">
                      <ArrowDownToLine className="h-4 w-4" strokeWidth={1.8} />
                    </span>
                    <span className="text-[15px] font-bold tracking-tight">fastmediadownload</span>
                  </Link>
                  <button
                    type="button"
                    onClick={() => setMobileOpen(false)}
                    aria-label="Close menu"
                    className="inline-flex items-center justify-center rounded-lg border border-[var(--border)] bg-[var(--surface)] p-2 text-[var(--fg)] transition-colors hover:bg-[var(--surface-2)]"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>

                {/* Independently scrollable navigation content */}
                <div
                  className="flex-1 overflow-y-auto overscroll-contain px-4 py-5 sm:px-6"
                  style={{
                    paddingBottom: "max(1.5rem, env(safe-area-inset-bottom, 0px))",
                    paddingLeft: "max(1rem, env(safe-area-inset-left, 0px))",
                    paddingRight: "max(1rem, env(safe-area-inset-right, 0px))",
                  }}
                >
                  <div className="mb-5 flex items-center justify-between border-b border-[var(--border)] pb-4">
                    <span className="text-xs font-medium text-[var(--fg-muted)]">Appearance</span>
                    <ThemeToggle />
                  </div>
                  <div className="grid gap-6 sm:grid-cols-2">
                    {TOOL_GROUPS.map((group) => (
                      <div key={group.platform}>
                        <p className="text-xs font-semibold uppercase tracking-wide text-[var(--fg-muted)]">
                          {group.label}
                        </p>
                        <div className="mt-2 flex flex-col gap-1">
                          {group.tools.map((tool) => (
                            <Link
                              key={tool.slug}
                              href={`/${tool.slug}`}
                              onClick={() => setMobileOpen(false)}
                              className="rounded-lg px-2 py-2 text-sm text-[var(--fg)] hover:bg-[var(--surface-2)]"
                            >
                              {tool.navLabel}
                            </Link>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>,
            document.body
          )
        : null}
    </header>
  );
}

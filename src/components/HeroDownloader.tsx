"use client";

import { useMemo, useRef, useState } from "react";
import { AlertCircle, ArrowRight, ClipboardPaste, Link2, Loader2, X } from "@/components/icons/VuesaxIcon";

import { ApiError, inspectMedia } from "@/lib/api";
import { detectPlatformFromInput } from "@/lib/platform";
import type { InspectResponse } from "@/types/media";
import { MediaResults } from "./MediaResults";
import { PlatformBadge } from "./PlatformBadge";

export function HeroDownloader() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<InspectResponse | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const detected = useMemo(() => detectPlatformFromInput(url), [url]);

  const handleInspect = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = url.trim();
    if (!trimmed) {
      setError("Paste a public YouTube, Facebook, Instagram, or TikTok URL first.");
      inputRef.current?.focus();
      return;
    }

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setError(null);
    setLoading(true);
    setResult(null);

    try {
      const inspected = await inspectMedia(trimmed, controller.signal);
      setResult(inspected);
    } catch (err) {
      if ((err as Error).name === "AbortError") return;
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Unable to reach the extraction server. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  const handlePaste = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        setUrl(text.trim());
        setError(null);
        inputRef.current?.focus();
      }
    } catch {
      inputRef.current?.focus();
    }
  };

  const handleClear = () => {
    abortRef.current?.abort();
    setUrl("");
    setError(null);
    setResult(null);
    inputRef.current?.focus();
  };

  return (
    <section id="top" className="relative overflow-hidden border-b border-[var(--border)] bg-[var(--bg)]">
      {/* Signature soft radial lime glow from reference */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-24 left-1/2 h-[540px] w-[760px] -translate-x-1/2 rounded-full blur-3xl"
        style={{ background: "radial-gradient(closest-side, var(--hero-glow), transparent 72%)" }}
      />
      {/* Ultra-thin decorative circular hairline rings cropped off viewport edges */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute top-32 -left-48 hidden h-[420px] w-[420px] rounded-full border border-[var(--border)]/80 lg:block"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute top-16 -right-44 hidden h-[380px] w-[380px] rounded-full border border-[var(--border)]/80 lg:block"
      />

      <div className="relative mx-auto max-w-5xl px-4 pt-14 pb-16 sm:px-6 sm:pt-20 sm:pb-22">
        <div className="mx-auto max-w-2xl text-center">
          <div className="inline-flex items-center gap-2 rounded-full border border-[var(--border)] bg-[var(--surface)]/95 px-3.5 py-1.5 text-[11px] font-semibold uppercase tracking-[0.12em] text-[var(--fg-muted)] shadow-xs">
            <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--lime)]" />
            <span>Free · Fast · No sign-up</span>
          </div>

          <h1 className="mt-6 text-[2.5rem] font-bold leading-[1.04] tracking-tight sm:text-[3.75rem]">
            <span className="block text-[var(--fg)]">Save public media.</span>
            <span className="block text-[var(--fg-secondary)]">Keep every moment.</span>
          </h1>
          <p className="mx-auto mt-5 max-w-xl text-[15px] leading-relaxed text-[var(--fg-muted)] sm:text-[17px]">
            Download public videos, Reels, Shorts, images, and MP3 audio from YouTube, Facebook, Instagram, TikTok, X, Reddit, and Pinterest — no fuss, just paste the link and go.
          </p>
        </div>

        {/* Floating elevated pill/rounded URL input bar */}
        <form onSubmit={handleInspect} className="mx-auto mt-9 max-w-[700px]" noValidate>
          <div className="flex flex-col gap-2 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-2 shadow-[0_14px_40px_-18px_rgba(109,40,217,0.22)] transition-all focus-within:border-[var(--border-strong)] focus-within:ring-2 focus-within:ring-[var(--lime)]/40 sm:flex-row sm:items-center sm:rounded-full sm:pl-4 sm:pr-2 dark:shadow-[0_14px_40px_-18px_rgba(0,0,0,0.55)]">
            <div className="flex min-w-0 flex-1 items-center gap-2.5 px-2 sm:px-0">
              <Link2 className="h-4 w-4 shrink-0 text-[var(--fg-muted)]" />
              <input
                ref={inputRef}
                type="url"
                inputMode="url"
                value={url}
                onChange={(e) => {
                  setUrl(e.target.value);
                  if (error) setError(null);
                }}
                placeholder="Paste your video, post, reel, or pin link here"
                aria-label="Media URL"
                className="w-full min-w-0 bg-transparent py-2.5 text-sm text-[var(--fg)] placeholder:text-[var(--fg-muted)]/75 focus:outline-none sm:text-[15px]"
              />
              {url ? (
                <button
                  type="button"
                  onClick={handleClear}
                  aria-label="Clear URL"
                  className="shrink-0 rounded-full p-1.5 text-[var(--fg-muted)] transition-colors hover:bg-[var(--surface-muted)] hover:text-[var(--fg)]"
                >
                  <X className="h-4 w-4" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={handlePaste}
                  className="inline-flex shrink-0 items-center gap-1 rounded-full px-3 py-1.5 text-xs font-semibold text-[var(--fg)] transition-colors hover:bg-[var(--surface-muted)]"
                >
                  <ClipboardPaste className="h-3.5 w-3.5 text-[var(--fg-muted)]" />
                  <span>Paste</span>
                </button>
              )}
            </div>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[var(--accent)] px-6 text-sm font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-65 sm:shrink-0 sm:rounded-full"
            >
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Inspecting...</span>
                </>
              ) : (
                <>
                  <span>Download</span>
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </div>

          {/* Trust strip / live platform detection */}
          <div className="mt-4 flex min-h-6 items-center justify-center px-1 text-center">
            {detected ? (
              <div className="inline-flex items-center gap-2 text-xs text-[var(--fg-muted)]">
                <span>Detected:</span>
                <PlatformBadge platform={detected.platform} suffix={detected.contentLabel} />
              </div>
            ) : url.trim().length > 8 ? (
              <p className="text-xs text-[var(--warning-fg)]">
                Supported: youtube.com, facebook.com, instagram.com, tiktok.com, x.com, twitter.com, reddit.com, pinterest.com, pin.it
              </p>
            ) : (
              <div className="flex flex-wrap items-center justify-center gap-x-5 gap-y-1.5 text-xs font-medium text-[var(--fg-muted)]">
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-1.5 w-1.5 rounded-full bg-[var(--lime)]" />
                  HD quality
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-1.5 w-1.5 rounded-full bg-[var(--lime)]" />
                  Real source formats
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-1.5 w-1.5 rounded-full bg-[var(--lime)]" />
                  Works on any device
                </span>
              </div>
            )}
          </div>

          {error ? (
            <div
              role="alert"
              className="mt-4 flex items-start gap-2 rounded-xl border border-[var(--danger-border)] bg-[var(--danger-bg)] px-4 py-3 text-left text-sm text-[var(--danger-fg)]"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          ) : null}
        </form>

        {result ? <MediaResults media={result} onReset={handleClear} /> : null}
      </div>
    </section>
  );
}

"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowDownToLine } from "@/components/icons/VuesaxIcon";

import { fetchPublicFeatures, SLUG_TO_FEATURE_KEY, type FeatureRecord } from "@/lib/features";

// Build reverse map from feature_key -> verified existing route slug
const FEATURE_KEY_TO_SLUG: Record<string, string> = {};
for (const [slug, key] of Object.entries(SLUG_TO_FEATURE_KEY)) {
  if (!FEATURE_KEY_TO_SLUG[key]) {
    FEATURE_KEY_TO_SLUG[key] = slug;
  }
}

const VIDEO_KEY_SUFFIXES = ["_video", "_reels", "_shorts", "_mp4"];

const WEBSITE_LINKS = [
  { href: "/about", label: "About Us" },
  { href: "/contact", label: "Contact" },
  { href: "/privacy-policy", label: "Privacy Policy" },
  { href: "/terms-of-service", label: "Terms of Service" },
  { href: "/copyright", label: "Copyright / DMCA" },
  { href: "/disclaimer", label: "Disclaimer" },
];

const RESOURCE_LINKS = [
  { href: "/", label: "Universal Downloader" },
  { href: "/#platforms", label: "Supported Platforms" },
  { href: "/#how-it-works", label: "How It Works" },
  { href: "/#faq", label: "FAQ" },
];

// Lightweight module-level cache (60s TTL) to avoid redundant API calls across renders
let cachedFeatures: FeatureRecord[] | null = null;
let cachedAt = 0;
let inflight: Promise<FeatureRecord[]> | null = null;
const CACHE_TTL_MS = 60_000;

function loadFeaturesOnce(): Promise<FeatureRecord[]> {
  const now = Date.now();
  if (cachedFeatures && now - cachedAt < CACHE_TTL_MS) {
    return Promise.resolve(cachedFeatures);
  }
  if (inflight) return inflight;
  inflight = fetchPublicFeatures()
    .then((data) => {
      cachedFeatures = data;
      cachedAt = Date.now();
      return data;
    })
    .finally(() => {
      inflight = null;
    });
  return inflight;
}

function isVideoFeature(key: string): boolean {
  return VIDEO_KEY_SUFFIXES.some((s) => key.endsWith(s));
}

export function Footer() {
  const [features, setFeatures] = useState<FeatureRecord[]>(() => cachedFeatures ?? []);

  useEffect(() => {
    let active = true;
    void loadFeaturesOnce().then((list) => {
      if (active && list.length > 0) setFeatures(list);
    });
    return () => {
      active = false;
    };
  }, []);

  const { videoLinks, otherLinks } = useMemo(() => {
    const enabled = features.filter((f) => f.status === "enabled");
    const videos: Array<{ key: string; label: string; href: string }> = [];
    const others: Array<{ key: string; label: string; href: string }> = [];

    for (const feat of enabled) {
      const slug = FEATURE_KEY_TO_SLUG[feat.key];
      const href = slug ? `/${slug}` : "/#top";
      const entry = { key: feat.key, label: feat.name, href };
      if (isVideoFeature(feat.key)) {
        videos.push(entry);
      } else {
        others.push(entry);
      }
    }
    return { videoLinks: videos, otherLinks: others };
  }, [features]);

  return (
    <footer className="border-t border-[var(--border)] bg-[var(--bg)]">
      <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6">
        <div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-5">
          {/* Column 1 — Brand */}
          <div className="sm:col-span-2 lg:col-span-1">
            <Link href="/" className="inline-flex items-center gap-2 text-[var(--fg)]">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#6d28d9] text-[#f3e8ff] dark:bg-[#a78bfa] dark:text-[#140e24]">
                <ArrowDownToLine className="h-3.5 w-3.5" strokeWidth={1.8} />
              </span>
              <span className="text-sm font-bold tracking-tight">fastmediadownload</span>
            </Link>
            <p className="mt-3 text-xs leading-relaxed text-[var(--fg-muted)]">
              Inspect and save publicly accessible videos, audio, images, and thumbnails from YouTube, Facebook, Instagram, TikTok, X, Reddit, and Pinterest.
            </p>
          </div>

          {/* Column 2 — Video Downloaders (Dynamic from registry) */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--fg)]">
              Video Downloaders
            </h3>
            <ul className="mt-3 space-y-2">
              {videoLinks.length === 0 ? (
                <li className="text-xs text-[var(--fg-muted)]">Loading tools...</li>
              ) : (
                videoLinks.map((item) => (
                  <li key={item.key}>
                    <Link
                      href={item.href}
                      className="text-xs text-[var(--fg-muted)] transition-colors hover:text-[var(--fg)]"
                    >
                      {item.label}
                    </Link>
                  </li>
                ))
              )}
            </ul>
          </div>

          {/* Column 3 — Other Download Tools (Dynamic from registry) */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--fg)]">
              Other Download Tools
            </h3>
            <ul className="mt-3 space-y-2">
              {otherLinks.length === 0 ? (
                <li className="text-xs text-[var(--fg-muted)]">Loading tools...</li>
              ) : (
                otherLinks.map((item) => (
                  <li key={item.key}>
                    <Link
                      href={item.href}
                      className="text-xs text-[var(--fg-muted)] transition-colors hover:text-[var(--fg)]"
                    >
                      {item.label}
                    </Link>
                  </li>
                ))
              )}
            </ul>
          </div>

          {/* Column 4 — Website (All 6 CMS-managed pages) */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--fg)]">
              Website
            </h3>
            <ul className="mt-3 space-y-2">
              {WEBSITE_LINKS.map((item) => (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className="text-xs text-[var(--fg-muted)] transition-colors hover:text-[var(--fg)]"
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Column 5 — Support / Resources */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--fg)]">
              Resources
            </h3>
            <ul className="mt-3 space-y-2">
              {RESOURCE_LINKS.map((item) => (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className="text-xs text-[var(--fg-muted)] transition-colors hover:text-[var(--fg)]"
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col gap-2 border-t border-[var(--border)] pt-6 text-xs text-[var(--fg-muted)] sm:flex-row sm:items-center sm:justify-between">
          <p>
            <span className="font-semibold text-[var(--fg)]">fastmediadownload</span> — Public media utility.
          </p>
          <p className="max-w-md sm:text-right">
            Only download content you have permission to save. Does not bypass DRM, private content, or platform access controls.
          </p>
        </div>
      </div>
    </footer>
  );
}

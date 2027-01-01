"use client";

import { useEffect, useMemo, useState } from "react";
import Image from "next/image";
import Link from "next/link";

import { fetchPublicFeatures, SLUG_TO_FEATURE_KEY, type FeatureRecord } from "@/lib/features";

interface FooterLinkItem {
  label: string;
  href: string;
  featureKey?: string;
}

interface FooterPlatformSection {
  id: string;
  title: string;
  links: FooterLinkItem[];
}

const PLATFORM_SECTIONS: FooterPlatformSection[] = [
  {
    id: "youtube",
    title: "YouTube",
    links: [
      { label: "YouTube Video Downloader", href: "/youtube-video-downloader" },
      { label: "YouTube Shorts Downloader", href: "/youtube-shorts-downloader" },
      { label: "YouTube to MP3", href: "/youtube-to-mp3" },
      { label: "YouTube to MP4", href: "/youtube-to-mp4" },
      { label: "YouTube Thumbnail Downloader", href: "/youtube-thumbnail-downloader" },
    ],
  },
  {
    id: "instagram",
    title: "Instagram",
    links: [
      { label: "Instagram Reels Downloader", href: "/instagram-reels-downloader" },
      { label: "Instagram Video Downloader", href: "/instagram-video-downloader" },
      { label: "Instagram Audio Downloader", href: "/instagram-to-mp3" },
      { label: "Instagram Photo Downloader", href: "/instagram-photo-downloader" },
      { label: "Instagram Carousel Downloader", href: "/instagram-carousel-downloader" },
      { label: "Instagram Post Downloader", href: "/instagram-post-downloader" },
      { label: "Instagram Profile Picture Downloader", href: "/instagram-profile-picture-downloader" },
    ],
  },
  {
    id: "facebook",
    title: "Facebook",
    links: [
      { label: "Facebook Video Downloader", href: "/facebook-video-downloader" },
      { label: "Facebook Reels Downloader", href: "/facebook-reels-downloader" },
      { label: "Facebook Audio Downloader", href: "/facebook-to-mp3" },
      { label: "Facebook Photo Downloader", href: "/facebook-photo-downloader" },
      { label: "Facebook Post Downloader", href: "/facebook-post-downloader" },
      { label: "Facebook Profile Picture Downloader", href: "/facebook-profile-picture-downloader" },
    ],
  },
  {
    id: "tiktok",
    title: "TikTok",
    links: [
      { label: "TikTok Video Downloader", href: "/tiktok-video-downloader" },
      { label: "TikTok Audio Downloader", href: "/tiktok-to-mp3" },
      { label: "TikTok Photo Downloader", href: "/tiktok-photo-downloader" },
      { label: "TikTok Slideshow Downloader", href: "/tiktok-slideshow-downloader" },
      { label: "TikTok Profile Picture Downloader", href: "/tiktok-profile-picture-downloader" },
    ],
  },
  {
    id: "twitter",
    title: "Twitter / X",
    links: [
      { label: "Twitter/X Video Downloader", href: "/twitter-video-downloader" },
    ],
  },
  {
    id: "pinterest",
    title: "Pinterest",
    links: [
      { label: "Pinterest Video Downloader", href: "/pinterest-video-downloader" },
    ],
  },
  {
    id: "reddit",
    title: "Reddit",
    links: [
      { label: "Reddit Video Downloader", href: "/reddit-video-downloader" },
    ],
  },
];

const WEBSITE_LINKS: FooterLinkItem[] = [
  { href: "/about", label: "About Us" },
  { href: "/contact", label: "Contact" },
  { href: "/privacy-policy", label: "Privacy Policy" },
  { href: "/terms-of-service", label: "Terms of Service" },
  { href: "/copyright", label: "Copyright / DMCA" },
  { href: "/disclaimer", label: "Disclaimer" },
];

const RESOURCE_LINKS: FooterLinkItem[] = [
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

const linkClassName =
  "inline-block text-[13px] leading-snug text-[var(--fg-muted)] transition-colors duration-150 hover:text-[var(--fg)] focus-visible:text-[var(--fg)] focus-visible:underline focus-visible:outline-none";

const headingClassName =
  "text-[11px] font-semibold uppercase tracking-[0.08em] text-[var(--fg)]";

function FooterNavSection({
  title,
  ariaLabel,
  links,
}: {
  title: string;
  ariaLabel: string;
  links: FooterLinkItem[];
}) {
  if (links.length === 0) return null;
  return (
    <nav aria-label={ariaLabel} className="min-w-0">
      <h3 className={headingClassName}>{title}</h3>
      <ul className="mt-3 space-y-2">
        {links.map((item) => (
          <li key={item.href}>
            <Link href={item.href} className={linkClassName}>
              {item.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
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

  // Build disabled/maintenance feature key set only once registry loads.
  // Default state renders all verified existing routes for immediate SEO crawlability.
  const visibleSections = useMemo(() => {
    if (features.length === 0) return PLATFORM_SECTIONS;

    const statusByKey = new Map<string, FeatureRecord["status"]>();
    for (const f of features) {
      statusByKey.set(f.key, f.status);
    }

    return PLATFORM_SECTIONS.map((section) => ({
      ...section,
      links: section.links.filter((link) => {
        const slug = link.href.replace(/^\//, "");
        const featureKey = SLUG_TO_FEATURE_KEY[slug];
        if (!featureKey) return true;
        const status = statusByKey.get(featureKey);
        return status === undefined || status === "enabled";
      }),
    })).filter((section) => section.links.length > 0);
  }, [features]);

  const sectionById = useMemo(() => {
    const map = new Map<string, FooterPlatformSection>();
    for (const s of visibleSections) map.set(s.id, s);
    return map;
  }, [visibleSections]);

  const rowOneIds = ["youtube", "instagram", "facebook", "tiktok"];
  const rowTwoIds = ["twitter", "pinterest", "reddit"];

  return (
    <footer className="border-t border-[var(--border)] bg-[var(--bg)]">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-14">
        <div className="grid grid-cols-1 gap-x-8 gap-y-10 min-[420px]:grid-cols-2 md:grid-cols-3 lg:grid-cols-5">
          {/* Row 1, Col 1 — Brand */}
          <div className="min-w-0 min-[420px]:col-span-2 md:col-span-3 lg:col-span-1">
            <Link
              href="/"
              className="inline-flex items-center gap-2.5 text-[var(--fg)] transition-opacity hover:opacity-85 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--accent)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--bg)] rounded-md"
            >
              <Image
                src="/fastmedia-icon.svg"
                alt=""
                width={28}
                height={28}
                className="h-7 w-7 shrink-0"
              />
              <span className="text-[15px] font-bold tracking-tight">FastMedia Downloader</span>
            </Link>
            <p className="mt-3 max-w-xs text-[13px] leading-relaxed text-[var(--fg-muted)]">
              Inspect and save publicly accessible videos, audio, images, and thumbnails from supported social platforms.
            </p>
          </div>

          {/* Row 1, Cols 2–5 — Primary Platforms */}
          {rowOneIds.map((id) => {
            const section = sectionById.get(id);
            if (!section) return null;
            return (
              <FooterNavSection
                key={section.id}
                title={section.title}
                ariaLabel={`${section.title} download tools`}
                links={section.links}
              />
            );
          })}

          {/* Row 2, Cols 1–2 — Website & Resources */}
          <FooterNavSection
            title="Website"
            ariaLabel="Website and legal pages"
            links={WEBSITE_LINKS}
          />
          <FooterNavSection
            title="Resources"
            ariaLabel="Resources"
            links={RESOURCE_LINKS}
          />

          {/* Row 2, Cols 3–5 — Additional Platforms */}
          {rowTwoIds.map((id) => {
            const section = sectionById.get(id);
            if (!section) return null;
            return (
              <FooterNavSection
                key={section.id}
                title={section.title}
                ariaLabel={`${section.title} download tools`}
                links={section.links}
              />
            );
          })}
        </div>

        {/* Bottom copyright & legal notice */}
        <div className="mt-12 flex flex-col gap-2 border-t border-[var(--border)] pt-6 text-xs text-[var(--fg-muted)] sm:flex-row sm:items-center sm:justify-between">
          <p>
            <span className="font-semibold text-[var(--fg)]">FastMedia Downloader</span> — Public media utility.
          </p>
          <p className="max-w-md sm:text-right">
            Only download content you have permission to save. Does not bypass DRM, private content, or platform access controls.
          </p>
        </div>
      </div>
    </footer>
  );
}

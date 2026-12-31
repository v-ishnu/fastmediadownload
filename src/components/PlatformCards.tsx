import { Check } from "@/components/icons/VuesaxIcon";
import { PlatformBadge } from "./PlatformBadge";
import type { Platform } from "@/types/media";

const PLATFORMS: Array<{
  platform: Platform;
  description: string;
  capabilities: string[];
}> = [
  {
    platform: "youtube",
    description: "Inspect and download publicly available videos, Shorts, thumbnails, and audio tracks.",
    capabilities: [
      "YouTube Video Downloader",
      "YouTube Shorts Downloader",
      "YouTube Thumbnail Downloader",
      "YouTube to MP4 & MP3",
    ],
  },
  {
    platform: "facebook",
    description: "Save public Facebook videos, Reels, and supported share links in real source formats.",
    capabilities: [
      "Facebook Video & Watch Links",
      "Facebook Reels Downloader",
      "Share & fb.watch Resolution",
      "Facebook to MP4 & MP3",
    ],
  },
  {
    platform: "instagram",
    description: "Extract publicly accessible Instagram Reels, video posts, and carousels when allowed.",
    capabilities: [
      "Instagram Reels Downloader",
      "Accessible Post & Carousel Media",
      "Audio Extraction from Reels",
      "Instagram to MP4 & MP3",
    ],
  },
  {
    platform: "tiktok",
    description: "Inspect and download publicly accessible TikTok videos, short links, and audio tracks.",
    capabilities: [
      "TikTok Video Downloader",
      "vm.tiktok & vt.tiktok Links",
      "Thumbnail Preview & Save",
      "TikTok to MP4 & MP3",
    ],
  },
  {
    platform: "twitter",
    description: "Save public Twitter / X videos, GIFs, images, and multi-media posts.",
    capabilities: [
      "X / Twitter Video Posts",
      "Public Images & GIFs",
      "Multi-Media Post Support",
      "Available Quality Selection",
    ],
  },
  {
    platform: "reddit",
    description: "Download public Reddit videos (with FFmpeg merged audio), images, GIFs, and galleries.",
    capabilities: [
      "Reddit Videos + Audio Merge",
      "Multi-Image Galleries & ZIP",
      "redd.it & old.reddit.com",
      "Public GIF & Image Posts",
    ],
  },
  {
    platform: "pinterest",
    description: "Save public Pinterest image pins, video pins, and pin.it short URLs.",
    capabilities: [
      "Original Quality Image Pins",
      "Public Video Pins",
      "pin.it Redirect Resolution",
      "Preview & Direct Download",
    ],
  },
];

export function PlatformCards() {
  return (
    <section id="platforms" className="border-b border-[var(--border)] bg-[var(--bg-alt)]">
      <div className="mx-auto max-w-5xl px-4 py-16 sm:px-6 sm:py-20">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div className="max-w-xl">
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[var(--lime-ink)]">
              Supported platforms
            </p>
            <h2 className="mt-2 text-2xl font-bold tracking-tight text-[var(--fg)] sm:text-[32px]">
              One downloader. Seven platforms.
            </h2>
          </div>
          <p className="max-w-sm text-sm leading-relaxed text-[var(--fg-muted)]">
            Unified Python extraction engine with real source formats and shared FFmpeg conversion.
          </p>
        </div>

        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {PLATFORMS.map((item) => (
            <div
              key={item.platform}
              className="flex flex-col rounded-2xl border border-[var(--border)] bg-[var(--bg)] p-6 transition-all hover:border-[var(--border-strong)] hover:shadow-sm"
            >
              <div>
                <PlatformBadge platform={item.platform} size="md" />
              </div>
              <p className="mt-4 text-[13.5px] leading-relaxed text-[var(--fg-muted)]">{item.description}</p>
              <ul className="mt-5 space-y-2 text-[13px] text-[var(--fg)]">
                {item.capabilities.map((cap) => (
                  <li key={cap} className="flex items-start gap-2">
                    <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--fg-secondary)]" strokeWidth={1.8} />
                    <span>{cap}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

"use client";

import { useState } from "react";
import { ChevronDown } from "@/components/icons/VuesaxIcon";

const FAQS = [
  {
    question: "Do I need an account or login?",
    answer:
      "No. fastmediadownload is completely public. You never need to create an account, log in, or provide platform credentials. IP-based rate limiting keeps the service responsive for everyone.",
  },
  {
    question: "Why aren't certain private or restricted links available?",
    answer:
      "Only publicly accessible media is supported. fastmediadownload does not bypass authentication, private-account settings, age gates, regional blocks, or DRM protections.",
  },
  {
    question: "Why do different videos show different resolutions?",
    answer:
      "We never hardcode or fabricate quality options. You only see the exact resolutions, containers, and audio tracks reported by the source media.",
  },
  {
    question: "How long are downloaded files kept on the server?",
    answer:
      "Generated media files and cached thumbnails are stored temporarily with opaque random tokens and automatically deleted after their short expiry window.",
  },
  {
    question: "Can I extract just the audio as MP3?",
    answer:
      "Yes. When the source provides an accessible audio or video stream (such as YouTube videos, Facebook Reels, Instagram Reels, or TikTok videos), choose the MP3 Audio tab to convert it with FFmpeg. Standalone Instagram audio-page URLs (/reels/audio/...) do not expose downloadable media directly.",
  },
  {
    question: "Are TikTok photo posts and image-only posts supported?",
    answer:
      "fastmediadownload only shows downloadable options when the extraction engine can legitimately access the underlying media. Public TikTok videos and short links are supported; photo slideshows, static image-only Facebook posts, and login-gated Instagram items may be unavailable.",
  },
];

export function FaqSection() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  return (
    <section id="faq" className="border-t border-[var(--border)] bg-[var(--bg-alt)]">
      <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6 sm:py-20">
        <div className="text-center">
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[var(--lime-ink)]">
            FAQ
          </p>
          <h2 className="mt-2 text-2xl font-bold tracking-tight text-[var(--fg)] sm:text-[32px]">
            Frequently asked questions
          </h2>
        </div>

        <div className="mt-8 divide-y divide-[var(--border)] overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--bg)]">
          {FAQS.map((item, idx) => {
            const isOpen = openIndex === idx;
            return (
              <div key={item.question}>
                <button
                  type="button"
                  onClick={() => setOpenIndex(isOpen ? null : idx)}
                  aria-expanded={isOpen}
                  className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-sm font-medium text-[var(--fg)] transition-colors hover:bg-[var(--surface-2)] sm:text-[15px]"
                >
                  <span>{item.question}</span>
                  <ChevronDown
                    className={`h-4 w-4 shrink-0 text-[var(--fg-muted)] transition-transform ${
                      isOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>
                {isOpen ? (
                  <div className="px-5 pb-4 text-sm leading-relaxed text-[var(--fg-muted)]">
                    {item.answer}
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

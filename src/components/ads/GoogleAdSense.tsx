"use client";

import { useEffect, useRef } from "react";
import Script from "next/script";

import { ADSENSE_CLIENT_ID, ADSENSE_ENABLED, isValidAdSlot } from "@/config/ads";

declare global {
  interface Window {
    adsbygoogle?: Record<string, unknown>[];
  }
}

/**
 * Loads the official Google AdSense script once globally, ONLY when
 * NEXT_PUBLIC_ADSENSE_ENABLED=true and a valid ca-pub-* client ID is configured.
 */
export function GoogleAdSenseScript() {
  if (!ADSENSE_ENABLED || !ADSENSE_CLIENT_ID) {
    return null;
  }
  return (
    <Script
      id="google-adsense-script"
      async
      strategy="afterInteractive"
      crossOrigin="anonymous"
      src={`https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${ADSENSE_CLIENT_ID}`}
    />
  );
}

interface AdSlotProps {
  slot: string | undefined;
  className?: string;
}

/**
 * Policy-compliant responsive AdSense container with reserved space (prevents CLS)
 * and a clear "Advertisement" label. Renders nothing unless both AdSense and a
 * valid numeric ad-unit slot ID are configured.
 */
export function AdSlot({ slot, className = "" }: AdSlotProps) {
  const pushedRef = useRef(false);

  useEffect(() => {
    if (!ADSENSE_ENABLED || !isValidAdSlot(slot) || pushedRef.current) return;
    try {
      pushedRef.current = true;
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    } catch {
      // Ignore ad-blocker or uninitialized script errors without affecting downloader UX
    }
  }, [slot]);

  if (!ADSENSE_ENABLED || !ADSENSE_CLIENT_ID || !isValidAdSlot(slot)) {
    return null;
  }

  return (
    <aside
      aria-label="Advertisement"
      className={`mx-auto my-8 max-w-4xl px-4 sm:px-6 ${className}`}
    >
      <p className="mb-1.5 text-center text-[10px] font-medium uppercase tracking-wider text-zinc-400">
        Advertisement
      </p>
      <div className="flex min-h-[90px] w-full items-center justify-center overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface-muted)]">
        <ins
          className="adsbygoogle block w-full"
          style={{ display: "block" }}
          data-ad-client={ADSENSE_CLIENT_ID}
          data-ad-slot={slot}
          data-ad-format="auto"
          data-full-width-responsive="true"
        />
      </div>
    </aside>
  );
}

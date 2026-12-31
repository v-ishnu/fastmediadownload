import type { Metadata } from "next";

import { AdSlot } from "@/components/ads/GoogleAdSense";
import { FaqSection } from "@/components/FaqSection";
import { FeaturesSection } from "@/components/FeaturesSection";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import { HeroDownloader } from "@/components/HeroDownloader";
import { HowItWorks } from "@/components/HowItWorks";
import { PlatformCards } from "@/components/PlatformCards";
import { JsonLd } from "@/components/seo/JsonLd";
import { AD_SLOTS } from "@/config/ads";

const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://fastmediadownload.local").replace(/\/$/, "");

export const metadata: Metadata = {
  title: "FastMediaDownload – Free Online Video Downloader",
  description:
    "Download videos online from YouTube, Instagram, Facebook, TikTok, X, Reddit and Pinterest. FastMediaDownload makes downloading supported public media simple.",
  alternates: { canonical: "/" },
  openGraph: {
    type: "website",
    title: "FastMediaDownload – Free Online Video Downloader",
    description:
      "Download videos online from YouTube, Instagram, Facebook, TikTok, X, Reddit and Pinterest. FastMediaDownload makes downloading supported public media simple.",
    url: `${SITE_URL}/`,
    siteName: "FastMediaDownload",
  },
  twitter: {
    card: "summary_large_image",
    title: "FastMediaDownload – Free Online Video Downloader",
    description:
      "Download videos online from YouTube, Instagram, Facebook, TikTok, X, Reddit and Pinterest.",
  },
};

export default function HomePage() {
  const organizationJsonLd = {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: "FastMediaDownload",
    url: `${SITE_URL}/`,
    description:
      "Independent online media utility for inspecting and saving publicly accessible media from YouTube, Facebook, Instagram, TikTok, X, Reddit, and Pinterest.",
  };

  const websiteJsonLd = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: "FastMediaDownload",
    url: `${SITE_URL}/`,
    description:
      "Download videos online from YouTube, Instagram, Facebook, TikTok, X, Reddit and Pinterest.",
  };

  const softwareJsonLd = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    name: "FastMediaDownload",
    applicationCategory: "MultimediaApplication",
    operatingSystem: "Web",
    url: `${SITE_URL}/`,
    description:
      "Free web-based utility to inspect and download supported publicly accessible videos, audio, images, and thumbnails.",
    offers: {
      "@type": "Offer",
      price: "0",
      priceCurrency: "USD",
    },
  };

  return (
    <div className="min-h-screen flex flex-col bg-[var(--bg)] text-[var(--fg)]">
      <JsonLd data={organizationJsonLd} />
      <JsonLd data={websiteJsonLd} />
      <JsonLd data={softwareJsonLd} />
      <Header />
      <main className="flex-1">
        <HeroDownloader />
        <AdSlot slot={AD_SLOTS.homepageTop} />
        <PlatformCards />
        <HowItWorks />
        <AdSlot slot={AD_SLOTS.homepageMid} />
        <FeaturesSection />
        <FaqSection />
      </main>
      <Footer />
    </div>
  );
}

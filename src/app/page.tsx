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
import { HOME_FAQS } from "@/lib/home-faqs";
import {
  DEFAULT_DESCRIPTION,
  DEFAULT_TITLE,
  SITE_NAME,
  SITE_URL,
} from "@/lib/seo";

export const metadata: Metadata = {
  title: DEFAULT_TITLE,
  description: DEFAULT_DESCRIPTION,
  alternates: { canonical: "/" },
  openGraph: {
    type: "website",
    title: DEFAULT_TITLE,
    description: DEFAULT_DESCRIPTION,
    url: `${SITE_URL}/`,
    siteName: SITE_NAME,
  },
  twitter: {
    card: "summary_large_image",
    title: DEFAULT_TITLE,
    description: DEFAULT_DESCRIPTION,
  },
};

export default function HomePage() {
  const structuredDataGraph = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "Organization",
        "@id": `${SITE_URL}/#organization`,
        name: SITE_NAME,
        url: `${SITE_URL}/`,
        logo: {
          "@type": "ImageObject",
          url: `${SITE_URL}/fastmedia-icon.svg`,
          width: 512,
          height: 512,
        },
        description:
          "Independent online media utility for inspecting and saving publicly accessible media from YouTube, Facebook, Instagram, TikTok, X (Twitter), Reddit, and Pinterest.",
      },
      {
        "@type": "WebSite",
        "@id": `${SITE_URL}/#website`,
        name: SITE_NAME,
        url: `${SITE_URL}/`,
        inLanguage: "en",
        publisher: {
          "@id": `${SITE_URL}/#organization`,
        },
        description: DEFAULT_DESCRIPTION,
      },
      {
        "@type": "SoftwareApplication",
        "@id": `${SITE_URL}/#app`,
        name: SITE_NAME,
        applicationCategory: "MultimediaApplication",
        operatingSystem: "Any",
        browserRequirements: "Requires JavaScript",
        url: `${SITE_URL}/`,
        description: DEFAULT_DESCRIPTION,
        featureList: [
          "YouTube video, Shorts, thumbnail, MP4, and MP3 downloader",
          "Instagram Reels, video, photo, carousel, and profile picture downloader",
          "Facebook video, Reels, photo, post, and MP3 downloader",
          "TikTok video, slideshow, photo, profile picture, and MP3 downloader",
          "X (Twitter) public video downloader",
          "Reddit public video downloader",
          "Pinterest public video and pin media downloader",
        ],
        offers: {
          "@type": "Offer",
          price: "0",
          priceCurrency: "USD",
        },
      },
      {
        "@type": "HowTo",
        name: "How to download public media with FastMediaDownload",
        description:
          "Save publicly accessible videos, audio, images, and thumbnails in three simple steps.",
        step: [
          {
            "@type": "HowToStep",
            position: 1,
            name: "Copy the link",
            text: "Copy any public YouTube, Facebook, Instagram, TikTok, X, Reddit, or Pinterest link from your browser or app.",
          },
          {
            "@type": "HowToStep",
            position: 2,
            name: "Paste it above",
            text: "Drop your link into the input bar. Platform and real available resolutions, images, or audio tracks load automatically.",
          },
          {
            "@type": "HowToStep",
            position: 3,
            name: "Save your media",
            text: "Choose MP4, MP3, or original image quality and stream it straight to your device. Temporary files auto-expire.",
          },
        ],
      },
      {
        "@type": "FAQPage",
        mainEntity: HOME_FAQS.map((faq) => ({
          "@type": "Question",
          name: faq.question,
          acceptedAnswer: {
            "@type": "Answer",
            text: faq.answer,
          },
        })),
      },
    ],
  };

  return (
    <div className="min-h-screen flex flex-col bg-[var(--bg)] text-[var(--fg)]">
      <JsonLd data={structuredDataGraph} />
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

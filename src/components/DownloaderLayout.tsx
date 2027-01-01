import Link from "next/link";
import { ChevronRight } from "@/components/icons/VuesaxIcon";

import { AdSlot } from "@/components/ads/GoogleAdSense";
import { JsonLd } from "@/components/seo/JsonLd";
import { AD_SLOTS } from "@/config/ads";
import { SITE_NAME, SITE_URL } from "@/lib/seo";
import { PLATFORM_DISPLAY_NAMES, type ToolPageConfig } from "@/lib/tool-pages";
import { FeatureDownloader } from "./FeatureDownloader";
import { Footer } from "./Footer";
import { Header } from "./Header";
import { RelatedTools } from "./RelatedTools";

interface DownloaderLayoutProps {
  config: ToolPageConfig;
}

export function DownloaderLayout({ config }: DownloaderLayoutProps) {
  const platformName = PLATFORM_DISPLAY_NAMES[config.platform];
  const pageUrl = `${SITE_URL}/${config.slug}`;

  const breadcrumbJsonLd = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      {
        "@type": "ListItem",
        position: 1,
        name: "Home",
        item: `${SITE_URL}/`,
      },
      {
        "@type": "ListItem",
        position: 2,
        name: platformName,
        item: `${SITE_URL}/#${config.platform}`,
      },
      {
        "@type": "ListItem",
        position: 3,
        name: config.navLabel,
        item: pageUrl,
      },
    ],
  };

  const appJsonLd = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    name: `${config.title} — ${SITE_NAME}`,
    applicationCategory: "MultimediaApplication",
    operatingSystem: "Any",
    url: pageUrl,
    description: config.metaDescription,
    offers: {
      "@type": "Offer",
      price: "0",
      priceCurrency: "USD",
    },
  };

  const faqJsonLd =
    config.faqs.length > 0
      ? {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        mainEntity: config.faqs.map((faq) => ({
          "@type": "Question",
          name: faq.question,
          acceptedAnswer: {
            "@type": "Answer",
            text: faq.answer,
          },
        })),
      }
      : null;

  return (
    <div className="flex min-h-screen flex-col bg-[var(--bg)] text-[var(--fg)]">
      <JsonLd data={breadcrumbJsonLd} />
      <JsonLd data={appJsonLd} />
      {faqJsonLd ? <JsonLd data={faqJsonLd} /> : null}
      <Header />
      <main className="flex-1 bg-[var(--bg)] pb-12">
        <div className="mx-auto max-w-4xl px-4 pt-8 sm:px-6 sm:pt-12">
          {/* Breadcrumbs */}
          <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-1.5 text-xs text-[var(--fg-muted)]">
            <Link href="/" className="transition-colors hover:text-[var(--fg)]">
              Home
            </Link>
            <ChevronRight className="h-3 w-3 opacity-60" />
            <span>{PLATFORM_DISPLAY_NAMES[config.platform]}</span>
            <ChevronRight className="h-3 w-3 opacity-60" />
            <span className="font-medium text-[var(--fg)]">{config.navLabel}</span>
          </nav>

          {/* Heading & SEO Intro */}
          <h1 className="mt-4 text-3xl font-bold tracking-tight text-[var(--fg)] sm:text-4xl">
            {config.title}
          </h1>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[var(--fg-muted)] sm:text-base">
            {config.intro}
          </p>
        </div>

        <AdSlot slot={AD_SLOTS.toolAfterIntro} />

        <FeatureDownloader config={config} />

        <AdSlot slot={AD_SLOTS.toolAfterResult} />

        {/* Page-specific FAQ */}
        {config.faqs.length > 0 ? (
          <section aria-label="Frequently asked questions" className="mx-auto mt-12 max-w-4xl px-4 sm:px-6">
            <h2 className="text-lg font-semibold tracking-tight text-[var(--fg)]">
              Frequently Asked Questions
            </h2>
            <div className="mt-4 divide-y divide-[var(--border)] rounded-2xl border border-[var(--border)] bg-[var(--surface)]">
              {config.faqs.map((faq) => (
                <div key={faq.question} className="p-5">
                  <h3 className="text-sm font-semibold text-[var(--fg)]">{faq.question}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-[var(--fg-muted)]">{faq.answer}</p>
                </div>
              ))}
            </div>
          </section>
        ) : null}

        <RelatedTools slugs={config.relatedSlugs} />
      </main>
      <Footer />
    </div>
  );
}

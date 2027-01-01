import Link from "next/link";
import { ChevronRight } from "@/components/icons/VuesaxIcon";

import { JsonLd } from "./seo/JsonLd";
import { Footer } from "./Footer";
import { Header } from "./Header";
import { SITE_URL } from "@/lib/seo";

interface PolicyLayoutProps {
  title: string;
  breadcrumb: string;
  description: string;
  children: React.ReactNode;
}

export function PolicyLayout({ title, breadcrumb, description, children }: PolicyLayoutProps) {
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
        name: breadcrumb,
      },
    ],
  };

  return (
    <div className="flex min-h-screen flex-col bg-[var(--bg)] text-[var(--fg)]">
      <JsonLd data={breadcrumbJsonLd} />
      <Header />
      <main className="flex-1 bg-[var(--bg)] pb-16">
        <div className="mx-auto max-w-3xl px-4 pt-8 sm:px-6 sm:pt-12">
          <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-[var(--fg-muted)]">
            <Link href="/" className="transition-colors hover:text-[var(--fg)]">
              Home
            </Link>
            <ChevronRight className="h-3 w-3 opacity-60" />
            <span className="font-medium text-[var(--fg)]">{breadcrumb}</span>
          </nav>

          <h1 className="mt-4 text-3xl font-bold tracking-tight text-[var(--fg)] sm:text-4xl">
            {title}
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-[var(--fg-muted)] sm:text-base">
            {description}
          </p>

          <article className="mt-8 space-y-6 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 text-sm leading-relaxed text-[var(--fg-muted)] sm:p-8 [&_h2]:text-[var(--fg)] [&_a]:text-[var(--fg)]">
            {children}
          </article>
        </div>
      </main>
      <Footer />
    </div>
  );
}

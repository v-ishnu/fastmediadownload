import type { Metadata } from "next";

import { CmsPublicPage } from "@/components/CmsPublicPage";
import { fetchPublicPageServer } from "@/lib/pages";

export const dynamic = "force-dynamic";

const FALLBACK = {
  title: "Disclaimer",
  breadcrumb: "Disclaimer",
  description: "Important notices regarding platform independence and technical limitations.",
  seoTitle: "Disclaimer — fastmediadownload",
  seoDescription: "Independence notice and technical limitations for fastmediadownload.",
  content:
    "<h2>Non-Affiliation Notice</h2><p>fastmediadownload is an independent service and is not affiliated with, endorsed by, or connected to YouTube, Google, Facebook, Instagram, Meta, TikTok, or ByteDance.</p><h2>Public Access Limitations</h2><p>fastmediadownload does not guarantee that every URL can be inspected or downloaded. Platforms frequently restrict unauthenticated access, apply rate limits, or gate personal posts and private profiles behind login walls. fastmediadownload does not bypass those restrictions.</p>",
};

export async function generateMetadata(): Promise<Metadata> {
  const page = await fetchPublicPageServer("disclaimer");
  return {
    title: page?.seo_title || FALLBACK.seoTitle,
    description: page?.seo_description || FALLBACK.seoDescription,
    alternates: { canonical: page?.canonical_url || "/disclaimer" },
  };
}

export default async function DisclaimerPage() {
  const page = await fetchPublicPageServer("disclaimer");
  return <CmsPublicPage page={page} fallback={FALLBACK} />;
}

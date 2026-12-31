import type { Metadata } from "next";

import { CmsPublicPage } from "@/components/CmsPublicPage";
import { fetchPublicPageServer } from "@/lib/pages";

export const dynamic = "force-dynamic";

const FALLBACK = {
  title: "About fastmediadownload",
  breadcrumb: "About Us",
  description: "An independent, privacy-focused web utility for inspecting and saving publicly accessible media.",
  seoTitle: "About Us — fastmediadownload",
  seoDescription:
    "Learn about fastmediadownload, an independent utility for inspecting and saving publicly accessible media from YouTube, Facebook, Instagram, and TikTok.",
  content:
    "<h2>What fastmediadownload Does</h2><p>fastmediadownload helps users inspect real, publicly exposed video, audio, thumbnail, and image metadata from YouTube, Facebook, Instagram, and TikTok links without requiring an account or browser extension.</p><h2>Independent Service</h2><p>fastmediadownload is an independent tool and is not affiliated with, endorsed by, or sponsored by YouTube, Google, Facebook, Instagram, Meta, or TikTok. All platform names and trademarks belong to their respective owners.</p><h2>Compliance &amp; Privacy</h2><p>fastmediadownload does not bypass login walls, private account restrictions, DRM, or CAPTCHA gates. Temporary downloaded files are served using short-lived tokens and deleted automatically after expiration.</p>",
};

export async function generateMetadata(): Promise<Metadata> {
  const page = await fetchPublicPageServer("about");
  return {
    title: page?.seo_title || FALLBACK.seoTitle,
    description: page?.seo_description || FALLBACK.seoDescription,
    alternates: { canonical: page?.canonical_url || "/about" },
  };
}

export default async function AboutPage() {
  const page = await fetchPublicPageServer("about");
  return <CmsPublicPage page={page} fallback={FALLBACK} />;
}

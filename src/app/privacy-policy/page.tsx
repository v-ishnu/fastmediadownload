import type { Metadata } from "next";

import { CmsPublicPage } from "@/components/CmsPublicPage";
import { fetchPublicPageServer } from "@/lib/pages";

export const dynamic = "force-dynamic";

const FALLBACK = {
  title: "Privacy Policy",
  breadcrumb: "Privacy Policy",
  description: "How fastmediadownload processes requests, temporary files, and optional third-party services.",
  seoTitle: "Privacy Policy — fastmediadownload",
  seoDescription:
    "How fastmediadownload handles submitted URLs, temporary files, rate limiting, and optional advertising cookies.",
  content:
    "<h2>1. No Accounts Required</h2><p>fastmediadownload does not require account creation, login credentials, or personal profiles to use the service. We do not request or collect social media passwords or cookies.</p><h2>2. Temporary Processing &amp; Deletion</h2><p>Submitted URLs are processed solely to inspect public metadata and prepare the requested download. Temporary media files and thumbnails are stored with random tokens and automatically deleted after a short expiration period.</p><h2>3. Rate Limiting &amp; Operational Logs</h2><p>Client IP addresses may be temporarily processed in memory for abuse prevention and rate limiting. Standard server logs exclude cookies, credentials, and private session data.</p><h2>4. Advertising &amp; Cookies</h2><p>If Google AdSense is enabled on this deployment, Google and its partners may use cookies to serve ads based on prior visits to this or other websites. Users can manage ad personalization settings in their Google Account or browser preferences.</p>",
};

export async function generateMetadata(): Promise<Metadata> {
  const page = await fetchPublicPageServer("privacy-policy");
  return {
    title: page?.seo_title || FALLBACK.seoTitle,
    description: page?.seo_description || FALLBACK.seoDescription,
    alternates: { canonical: page?.canonical_url || "/privacy-policy" },
  };
}

export default async function PrivacyPolicyPage() {
  const page = await fetchPublicPageServer("privacy-policy");
  return <CmsPublicPage page={page} fallback={FALLBACK} />;
}

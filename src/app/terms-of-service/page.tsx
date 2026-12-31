import type { Metadata } from "next";

import { CmsPublicPage } from "@/components/CmsPublicPage";
import { fetchPublicPageServer } from "@/lib/pages";

export const dynamic = "force-dynamic";

const FALLBACK = {
  title: "Terms of Service",
  breadcrumb: "Terms of Service",
  description: "By using fastmediadownload, you agree to the following terms and acceptable-use requirements.",
  seoTitle: "Terms of Service — fastmediadownload",
  seoDescription:
    "Terms governing acceptable use of fastmediadownload for inspecting and saving publicly accessible media.",
  content:
    "<h2>1. Permission &amp; Lawful Use</h2><p>You may only use fastmediadownload to download content that you own, have created, or have explicit permission from the rights holder to save. Publicly accessible media may still be protected by copyright.</p><h2>2. Prohibited Activities</h2><p>You agree not to attempt to bypass platform authentication, DRM, or privacy controls, abuse server resources, submit malicious URLs, or use automated scraping against this service.</p><h2>3. Service Availability</h2><p>fastmediadownload is provided &ldquo;as is&rdquo; without warranties of uninterrupted availability. External platforms may restrict or change public metadata access at any time.</p>",
};

export async function generateMetadata(): Promise<Metadata> {
  const page = await fetchPublicPageServer("terms-of-service");
  return {
    title: page?.seo_title || FALLBACK.seoTitle,
    description: page?.seo_description || FALLBACK.seoDescription,
    alternates: { canonical: page?.canonical_url || "/terms-of-service" },
  };
}

export default async function TermsOfServicePage() {
  const page = await fetchPublicPageServer("terms-of-service");
  return <CmsPublicPage page={page} fallback={FALLBACK} />;
}

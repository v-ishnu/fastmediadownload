import type { Metadata } from "next";

import { CmsPublicPage } from "@/components/CmsPublicPage";
import { fetchPublicPageServer } from "@/lib/pages";

export const dynamic = "force-dynamic";

const FALLBACK = {
  title: "Contact Us",
  breadcrumb: "Contact",
  description: "Questions, bug reports, or copyright inquiries regarding fastmediadownload.",
  seoTitle: "Contact Us — fastmediadownload",
  seoDescription: "How to reach the site operator for support, feedback, or copyright inquiries.",
  content:
    "<h2>General &amp; Copyright Inquiries</h2><p>fastmediadownload does not host user-uploaded media libraries or store permanent copies of third-party content. All downloads are generated transiently on request and deleted automatically.</p><p>To configure a public contact email for your deployment, update this page with your verified operator email address before submitting the site for Google AdSense review.</p><h2>Related Policies</h2><p>Please review our <a href=\"/copyright\">Copyright &amp; DMCA Policy</a> and <a href=\"/privacy-policy\">Privacy Policy</a> for more details.</p>",
};

export async function generateMetadata(): Promise<Metadata> {
  const page = await fetchPublicPageServer("contact");
  return {
    title: page?.seo_title || FALLBACK.seoTitle,
    description: page?.seo_description || FALLBACK.seoDescription,
    alternates: { canonical: page?.canonical_url || "/contact" },
  };
}

export default async function ContactPage() {
  const page = await fetchPublicPageServer("contact");
  return <CmsPublicPage page={page} fallback={FALLBACK} />;
}

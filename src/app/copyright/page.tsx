import type { Metadata } from "next";

import { CmsPublicPage } from "@/components/CmsPublicPage";
import { fetchPublicPageServer } from "@/lib/pages";

export const dynamic = "force-dynamic";

const FALLBACK = {
  title: "Copyright & DMCA Policy",
  breadcrumb: "Copyright",
  description: "Intellectual property notice and user responsibility statement.",
  seoTitle: "Copyright & DMCA Policy — fastmediadownload",
  seoDescription:
    "fastmediadownload respects intellectual property rights and does not host permanent copies of third-party media.",
  content:
    "<h2>No Permanent Media Hosting</h2><p>fastmediadownload does not host, archive, index, or redistribute copyrighted media libraries. Files requested by users are transiently processed from publicly accessible third-party URLs and automatically removed after expiry.</p><h2>User Responsibility</h2><p>Users are solely responsible for ensuring they hold the necessary rights or permission before downloading or reusing any media retrieved through this utility.</p><h2>Rights-Holder Requests</h2><p>If you believe this service is being misused to infringe your rights, please contact the site operator with the relevant URLs and proof of ownership so appropriate action can be taken.</p>",
};

export async function generateMetadata(): Promise<Metadata> {
  const page = await fetchPublicPageServer("copyright");
  return {
    title: page?.seo_title || FALLBACK.seoTitle,
    description: page?.seo_description || FALLBACK.seoDescription,
    alternates: { canonical: page?.canonical_url || "/copyright" },
  };
}

export default async function CopyrightPage() {
  const page = await fetchPublicPageServer("copyright");
  return <CmsPublicPage page={page} fallback={FALLBACK} />;
}

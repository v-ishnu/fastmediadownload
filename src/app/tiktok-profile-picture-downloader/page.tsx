import type { Metadata } from "next";

import { DownloaderLayout } from "@/components/DownloaderLayout";
import { getToolPageBySlug } from "@/lib/tool-pages";

const config = getToolPageBySlug("tiktok-profile-picture-downloader");

export const metadata: Metadata = {
  title: config.seoTitle,
  description: config.metaDescription,
  alternates: {
    canonical: "/tiktok-profile-picture-downloader",
  },
};

export default function ToolPage() {
  return <DownloaderLayout config={config} />;
}

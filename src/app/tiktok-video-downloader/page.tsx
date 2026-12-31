import type { Metadata } from "next";

import { DownloaderLayout } from "@/components/DownloaderLayout";
import { getToolPageBySlug } from "@/lib/tool-pages";

const config = getToolPageBySlug("tiktok-video-downloader");

export const metadata: Metadata = {
  title: config.seoTitle,
  description: config.metaDescription,
  alternates: {
    canonical: "/tiktok-video-downloader",
  },
};

export default function ToolPage() {
  return <DownloaderLayout config={config} />;
}

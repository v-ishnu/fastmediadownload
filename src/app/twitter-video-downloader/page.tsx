import type { Metadata } from "next";

import { DownloaderLayout } from "@/components/DownloaderLayout";
import { getToolPageBySlug } from "@/lib/tool-pages";

const config = getToolPageBySlug("twitter-video-downloader");

export const metadata: Metadata = {
  title: config.seoTitle,
  description: config.metaDescription,
  alternates: { canonical: "/twitter-video-downloader" },
  openGraph: {
    type: "website",
    title: config.seoTitle,
    description: config.metaDescription,
  },
};

export default function ToolPage() {
  return <DownloaderLayout config={config} />;
}

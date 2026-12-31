import type { Metadata } from "next";

import { DownloaderLayout } from "@/components/DownloaderLayout";
import { getToolPageBySlug } from "@/lib/tool-pages";

const config = getToolPageBySlug("reddit-video-downloader");

export const metadata: Metadata = {
  title: config.seoTitle,
  description: config.metaDescription,
  alternates: { canonical: "/reddit-video-downloader" },
  openGraph: {
    type: "website",
    title: config.seoTitle,
    description: config.metaDescription,
  },
};

export default function ToolPage() {
  return <DownloaderLayout config={config} />;
}

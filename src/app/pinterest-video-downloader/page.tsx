import type { Metadata } from "next";

import { DownloaderLayout } from "@/components/DownloaderLayout";
import { getToolPageBySlug } from "@/lib/tool-pages";

const config = getToolPageBySlug("pinterest-video-downloader");

export const metadata: Metadata = {
  title: config.seoTitle,
  description: config.metaDescription,
  alternates: { canonical: "/pinterest-video-downloader" },
  openGraph: {
    type: "website",
    title: config.seoTitle,
    description: config.metaDescription,
  },
};

export default function ToolPage() {
  return <DownloaderLayout config={config} />;
}

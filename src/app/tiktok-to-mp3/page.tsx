import type { Metadata } from "next";

import { DownloaderLayout } from "@/components/DownloaderLayout";
import { getToolPageBySlug } from "@/lib/tool-pages";

const config = getToolPageBySlug("tiktok-to-mp3");

export const metadata: Metadata = {
  title: config.seoTitle,
  description: config.metaDescription,
  alternates: {
    canonical: "/tiktok-to-mp3",
  },
};

export default function ToolPage() {
  return <DownloaderLayout config={config} />;
}

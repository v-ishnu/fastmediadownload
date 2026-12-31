import type { Metadata } from "next";

import { DownloaderLayout } from "@/components/DownloaderLayout";
import { getToolPageBySlug } from "@/lib/tool-pages";

const config = getToolPageBySlug("instagram-to-mp3");

export const metadata: Metadata = {
  title: config.seoTitle,
  description: config.metaDescription,
  alternates: {
    canonical: "/instagram-to-mp3",
  },
};

export default function ToolPage() {
  return <DownloaderLayout config={config} />;
}

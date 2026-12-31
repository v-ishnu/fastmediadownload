import type { Metadata } from "next";

import { DownloaderLayout } from "@/components/DownloaderLayout";
import { getToolPageBySlug } from "@/lib/tool-pages";

const config = getToolPageBySlug("instagram-profile-picture-downloader");

export const metadata: Metadata = {
  title: config.seoTitle,
  description: config.metaDescription,
  alternates: {
    canonical: "/instagram-profile-picture-downloader",
  },
};

export default function ToolPage() {
  return <DownloaderLayout config={config} />;
}

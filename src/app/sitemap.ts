import type { MetadataRoute } from "next";

import { fetchPublicPagesServer } from "@/lib/pages";
import { SITE_URL } from "@/lib/seo";
import { TOOL_PAGES } from "@/lib/tool-pages";

const PRIMARY_TOOL_SLUGS = new Set([
  "youtube-video-downloader",
  "youtube-shorts-downloader",
  "youtube-to-mp3",
  "youtube-to-mp4",
  "instagram-video-downloader",
  "instagram-reels-downloader",
  "facebook-video-downloader",
  "facebook-reels-downloader",
  "tiktok-video-downloader",
  "twitter-video-downloader",
  "reddit-video-downloader",
  "pinterest-video-downloader",
]);

const DEFAULT_POLICY_ROUTES = [
  "/about",
  "/contact",
  "/privacy-policy",
  "/terms-of-service",
  "/copyright",
  "/disclaimer",
];

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const now = new Date();
  const livePages = await fetchPublicPagesServer();
  const policyEntries: MetadataRoute.Sitemap =
    livePages.length > 0
      ? livePages.map((p) => ({
          url: `${SITE_URL}/${p.slug}`,
          lastModified: p.updated_at ? new Date(p.updated_at) : now,
          changeFrequency: "monthly" as const,
          priority: 0.4,
        }))
      : DEFAULT_POLICY_ROUTES.map((route) => ({
          url: `${SITE_URL}${route}`,
          lastModified: now,
          changeFrequency: "monthly" as const,
          priority: 0.4,
        }));

  const seen = new Set<string>();
  const entries: MetadataRoute.Sitemap = [
    {
      url: `${SITE_URL}/`,
      lastModified: now,
      changeFrequency: "weekly",
      priority: 1,
    },
    ...TOOL_PAGES.map((tool) => ({
      url: `${SITE_URL}/${tool.slug}`,
      lastModified: now,
      changeFrequency: "weekly" as const,
      priority: PRIMARY_TOOL_SLUGS.has(tool.slug) ? 0.9 : 0.8,
    })),
    ...policyEntries,
  ];

  return entries.filter((entry) => {
    if (seen.has(entry.url)) return false;
    seen.add(entry.url);
    return true;
  });
}

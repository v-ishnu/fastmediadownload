import type { MetadataRoute } from "next";

import { fetchPublicPagesServer } from "@/lib/pages";
import { TOOL_PAGES } from "@/lib/tool-pages";

const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://fastmediadownload.local").replace(/\/$/, "");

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

  return [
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
      priority: 0.8,
    })),
    ...policyEntries,
  ];
}

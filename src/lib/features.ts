import { ApiError, resolveApiUrl } from "./api";

export type FeatureStatus = "enabled" | "disabled" | "maintenance";

export interface FeatureRecord {
  key: string;
  name: string;
  description: string;
  platform: string;
  status: FeatureStatus;
  maintenance_message: string | null;
  updated_at: string;
  updated_by?: string;
}

export interface FeatureAuditLog {
  id: number;
  feature_key: string;
  old_status: string;
  new_status: string;
  old_message: string | null;
  new_message: string | null;
  actor: string;
  created_at: string;
}

export const SLUG_TO_FEATURE_KEY: Record<string, string> = {
  "youtube-video-downloader": "youtube_video",
  "youtube-shorts-downloader": "youtube_shorts",
  "youtube-thumbnail-downloader": "youtube_thumbnail",
  "youtube-to-mp3": "youtube_audio",
  "youtube-to-mp4": "youtube_mp4",
  "facebook-video-downloader": "facebook_video",
  "facebook-reels-downloader": "facebook_reels",
  "facebook-post-downloader": "facebook_post",
  "facebook-photo-downloader": "facebook_photo",
  "facebook-profile-picture-downloader": "facebook_profile_picture",
  "facebook-to-mp3": "facebook_audio",
  "instagram-reels-downloader": "instagram_reels",
  "instagram-video-downloader": "instagram_video",
  "instagram-post-downloader": "instagram_post",
  "instagram-photo-downloader": "instagram_photo",
  "instagram-carousel-downloader": "instagram_carousel",
  "instagram-profile-picture-downloader": "instagram_profile_picture",
  "instagram-to-mp3": "instagram_audio",
  "tiktok-video-downloader": "tiktok_video",
  "tiktok-photo-downloader": "tiktok_photo",
  "tiktok-slideshow-downloader": "tiktok_slideshow",
  "tiktok-profile-picture-downloader": "tiktok_profile_picture",
  "tiktok-to-mp3": "tiktok_audio",
  "twitter-video-downloader": "twitter_video",
  "reddit-video-downloader": "reddit_video",
  "pinterest-video-downloader": "pinterest_video",
};

export async function fetchPublicFeatures(): Promise<FeatureRecord[]> {
  try {
    const resp = await fetch(resolveApiUrl("/api/features"), {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!resp.ok) return [];
    const data = (await resp.json()) as { features?: FeatureRecord[] };
    return Array.isArray(data.features) ? data.features : [];
  } catch {
    return [];
  }
}

export async function fetchAdminFeatures(token: string): Promise<{
  features: FeatureRecord[];
  audit_logs: FeatureAuditLog[];
}> {
  const resp = await fetch(resolveApiUrl("/api/admin/features"), {
    method: "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
    cache: "no-store",
  });
  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    let code: string | undefined;
    try {
      const body = (await resp.json()) as { error?: string; code?: string };
      if (body.error) msg = body.error;
      code = body.code;
    } catch {
      // ignore
    }
    throw new ApiError(msg, resp.status, code);
  }
  return (await resp.json()) as { features: FeatureRecord[]; audit_logs: FeatureAuditLog[] };
}

export async function updateAdminFeature(
  token: string,
  key: string,
  payload: { status: FeatureStatus; maintenance_message?: string | null }
): Promise<FeatureRecord> {
  const resp = await fetch(resolveApiUrl(`/api/admin/features/${encodeURIComponent(key)}`), {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    let code: string | undefined;
    try {
      const body = (await resp.json()) as { error?: string; code?: string };
      if (body.error) msg = body.error;
      code = body.code;
    } catch {
      // ignore
    }
    throw new ApiError(msg, resp.status, code);
  }
  const data = (await resp.json()) as { feature: FeatureRecord };
  return data.feature;
}

export const SITE_NAME = "FastMediaDownload";

export const SITE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL || "https://fastmediadownload.com"
).replace(/\/$/, "");

export const DEFAULT_TITLE = "FastMediaDownload — Free Online Video & Media Downloader";

export const DEFAULT_DESCRIPTION =
  "Download public videos, Reels, Shorts, photos, thumbnails, and MP3 audio online from YouTube, Instagram, Facebook, TikTok, X (Twitter), Reddit, and Pinterest. Free, fast, no account required.";

export const SUPPORTED_PLATFORMS_LABEL =
  "YouTube, Instagram, Facebook, TikTok, X (Twitter), Reddit, and Pinterest";

export const SITE_KEYWORDS = [
  "online video downloader",
  "free video downloader",
  "youtube video downloader",
  "youtube shorts downloader",
  "youtube to mp3",
  "youtube to mp4",
  "youtube thumbnail downloader",
  "instagram video downloader",
  "instagram reels downloader",
  "instagram photo downloader",
  "instagram carousel downloader",
  "facebook video downloader",
  "facebook reels downloader",
  "tiktok video downloader",
  "tiktok slideshow downloader",
  "tiktok to mp3",
  "twitter video downloader",
  "x video downloader",
  "reddit video downloader",
  "pinterest video downloader",
  "social media downloader",
];

export function absoluteUrl(path = "/"): string {
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${SITE_URL}${normalized}`;
}

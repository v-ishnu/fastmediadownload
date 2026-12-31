import type { ContentType, Platform } from "@/types/media";

export interface DetectedClientPlatform {
  platform: Platform;
  contentType: ContentType;
  label: string;
  contentLabel: string;
}

const YOUTUBE_HOSTS = new Set([
  "youtube.com",
  "www.youtube.com",
  "m.youtube.com",
  "music.youtube.com",
  "youtu.be",
  "youtube-nocookie.com",
  "www.youtube-nocookie.com",
]);

const FACEBOOK_HOSTS = new Set([
  "facebook.com",
  "www.facebook.com",
  "m.facebook.com",
  "web.facebook.com",
  "fb.watch",
  "fb.com",
  "www.fb.com",
]);

const INSTAGRAM_HOSTS = new Set([
  "instagram.com",
  "www.instagram.com",
  "m.instagram.com",
]);

const TIKTOK_HOSTS = new Set([
  "tiktok.com",
  "www.tiktok.com",
  "m.tiktok.com",
  "vm.tiktok.com",
  "vt.tiktok.com",
]);

const TWITTER_HOSTS = new Set([
  "x.com",
  "www.x.com",
  "mobile.x.com",
  "twitter.com",
  "www.twitter.com",
  "mobile.twitter.com",
  "t.co",
]);

const REDDIT_HOSTS = new Set([
  "reddit.com",
  "www.reddit.com",
  "old.reddit.com",
  "new.reddit.com",
  "m.reddit.com",
  "redd.it",
  "v.redd.it",
  "i.redd.it",
]);

const PINTEREST_HOSTS = new Set([
  "pinterest.com",
  "www.pinterest.com",
  "in.pinterest.com",
  "uk.pinterest.com",
  "ca.pinterest.com",
  "au.pinterest.com",
  "de.pinterest.com",
  "fr.pinterest.com",
  "es.pinterest.com",
  "pin.it",
]);

export function detectPlatformFromInput(raw: string): DetectedClientPlatform | null {
  const trimmed = raw.trim();
  if (!trimmed) return null;

  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    return null;
  }

  if (parsed.protocol !== "https:" && parsed.protocol !== "http:") {
    return null;
  }

  const host = parsed.hostname.toLowerCase().replace(/\.$/, "");
  const path = parsed.pathname.toLowerCase();

  if (YOUTUBE_HOSTS.has(host)) {
    if (path.startsWith("/shorts/")) {
      return {
        platform: "youtube",
        contentType: "shorts",
        label: "YouTube",
        contentLabel: "Shorts",
      };
    }
    if (host === "music.youtube.com") {
      return {
        platform: "youtube",
        contentType: "audio",
        label: "YouTube",
        contentLabel: "Music",
      };
    }
    return {
      platform: "youtube",
      contentType: "video",
      label: "YouTube",
      contentLabel: "Video",
    };
  }

  if (FACEBOOK_HOSTS.has(host)) {
    if (path.startsWith("/reel/") || path.startsWith("/reels/") || path.startsWith("/share/r/")) {
      return {
        platform: "facebook",
        contentType: "reel",
        label: "Facebook",
        contentLabel: "Reel",
      };
    }
    if (path.includes("/cover")) {
      return {
        platform: "facebook",
        contentType: "cover_photo",
        label: "Facebook",
        contentLabel: "Cover Photo",
      };
    }
    if (path.includes("/picture")) {
      return {
        platform: "facebook",
        contentType: "profile_picture",
        label: "Facebook",
        contentLabel: "Profile Picture",
      };
    }
    if (path.startsWith("/media/set") || /\/albums?\/\d+/.test(path) || /\/[^/]+\/photos\/?$/.test(path)) {
      return {
        platform: "facebook",
        contentType: "album",
        label: "Facebook",
        contentLabel: "Photo Album",
      };
    }
    if (path.startsWith("/photo") || path.includes("/photos/")) {
      return {
        platform: "facebook",
        contentType: "image",
        label: "Facebook",
        contentLabel: "Image",
      };
    }
    if (path.includes("/posts/") || path.startsWith("/share/p/")) {
      return {
        platform: "facebook",
        contentType: "post",
        label: "Facebook",
        contentLabel: "Post",
      };
    }
    if (path === "/profile.php" && parsed.searchParams.has("id")) {
      return {
        platform: "facebook",
        contentType: "profile",
        label: "Facebook",
        contentLabel: "Profile",
      };
    }
    const fbSeg = path.match(/^\/([a-z0-9._-]{2,100})\/?$/i);
    if (fbSeg && !["watch", "reel", "reels", "photo", "photos", "share", "login", "help", "marketplace", "groups", "events", "gaming", "pages", "stories"].includes(fbSeg[1].toLowerCase())) {
      return {
        platform: "facebook",
        contentType: "profile",
        label: "Facebook",
        contentLabel: "Profile",
      };
    }
    return {
      platform: "facebook",
      contentType: "video",
      label: "Facebook",
      contentLabel: "Video",
    };
  }

  if (INSTAGRAM_HOSTS.has(host)) {
    if (path.startsWith("/reels/audio/")) {
      return {
        platform: "instagram",
        contentType: "audio",
        label: "Instagram",
        contentLabel: "Audio Page",
      };
    }
    if (path.startsWith("/reel/") || path.startsWith("/reels/") || path.startsWith("/share/reel/")) {
      return {
        platform: "instagram",
        contentType: "reel",
        label: "Instagram",
        contentLabel: "Reel",
      };
    }
    if (path.startsWith("/p/") || path.startsWith("/share/p/")) {
      return {
        platform: "instagram",
        contentType: "post",
        label: "Instagram",
        contentLabel: "Post",
      };
    }
    const igSeg = path.match(/^\/([a-z0-9._]{1,64})\/?$/i);
    if (igSeg && !["p", "reel", "reels", "tv", "share", "stories", "explore", "accounts", "direct", "about", "help", "login"].includes(igSeg[1].toLowerCase())) {
      return {
        platform: "instagram",
        contentType: "profile",
        label: "Instagram",
        contentLabel: "Profile",
      };
    }
    return {
      platform: "instagram",
      contentType: "post",
      label: "Instagram",
      contentLabel: "Media",
    };
  }

  if (TIKTOK_HOSTS.has(host)) {
    if (path.includes("/photo/")) {
      return {
        platform: "tiktok",
        contentType: "image",
        label: "TikTok",
        contentLabel: "Photo Post",
      };
    }
    if (path.startsWith("/music/")) {
      return {
        platform: "tiktok",
        contentType: "audio",
        label: "TikTok",
        contentLabel: "Audio",
      };
    }
    if (/^\/@[a-z0-9._]{1,64}\/?$/i.test(path)) {
      return {
        platform: "tiktok",
        contentType: "profile",
        label: "TikTok",
        contentLabel: "Profile",
      };
    }
    return {
      platform: "tiktok",
      contentType: "video",
      label: "TikTok",
      contentLabel: "Video",
    };
  }

  if (TWITTER_HOSTS.has(host)) {
    return {
      platform: "twitter",
      contentType: "post",
      label: "Twitter / X",
      contentLabel: "Post",
    };
  }

  if (REDDIT_HOSTS.has(host)) {
    if (host === "i.redd.it") {
      return { platform: "reddit", contentType: "image", label: "Reddit", contentLabel: "Image" };
    }
    if (host === "v.redd.it") {
      return { platform: "reddit", contentType: "video", label: "Reddit", contentLabel: "Video" };
    }
    if (path.startsWith("/gallery/")) {
      return { platform: "reddit", contentType: "album", label: "Reddit", contentLabel: "Gallery" };
    }
    return { platform: "reddit", contentType: "post", label: "Reddit", contentLabel: "Post" };
  }

  if (PINTEREST_HOSTS.has(host)) {
    return {
      platform: "pinterest",
      contentType: "post",
      label: "Pinterest",
      contentLabel: "Pin",
    };
  }

  return null;
}

export function getPlatformLabel(platform: Platform): string {
  switch (platform) {
    case "youtube":
      return "YouTube";
    case "facebook":
      return "Facebook";
    case "instagram":
      return "Instagram";
    case "tiktok":
      return "TikTok";
    case "twitter":
      return "Twitter / X";
    case "reddit":
      return "Reddit";
    case "pinterest":
      return "Pinterest";
  }
}

export function getContentTypeLabel(contentType: ContentType): string {
  switch (contentType) {
    case "video":
      return "Video";
    case "shorts":
      return "Shorts";
    case "reel":
      return "Reel";
    case "post":
      return "Post Media";
    case "audio":
      return "Audio";
    case "image":
      return "Image";
    case "carousel":
      return "Carousel";
    case "album":
      return "Photo Album";
    case "profile":
      return "Profile";
    case "profile_picture":
      return "Profile Picture";
    case "cover_photo":
      return "Cover Photo";
  }
}

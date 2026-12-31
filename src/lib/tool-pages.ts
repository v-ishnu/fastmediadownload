import type { ConversionType, Platform } from "@/types/media";

export type ToolMode =
  | "video"
  | "audio"
  | "thumbnail"
  | "image"
  | "carousel"
  | "profile_picture";

export interface ToolFaqItem {
  question: string;
  answer: string;
}

export interface ToolPageConfig {
  slug: string;
  navLabel: string;
  title: string;
  seoTitle: string;
  metaDescription: string;
  intro: string;
  platform: Platform;
  inputPlaceholder: string;
  buttonLabel: string;
  mode: ToolMode;
  defaultConversion: ConversionType;
  faqs: ToolFaqItem[];
  relatedSlugs: string[];
}

export const PLATFORM_DISPLAY_NAMES: Record<Platform, string> = {
  youtube: "YouTube",
  facebook: "Facebook",
  instagram: "Instagram",
  tiktok: "TikTok",
  twitter: "Twitter / X",
  reddit: "Reddit",
  pinterest: "Pinterest",
};

export const TOOL_PAGES: ToolPageConfig[] = [
  // ==================== YOUTUBE ====================
  {
    slug: "youtube-video-downloader",
    navLabel: "Video Downloader",
    title: "YouTube Video Downloader",
    seoTitle: "YouTube Video Downloader – FastMediaDownload",
    metaDescription:
      "Download YouTube videos online with available quality options. Inspect supported video and audio formats using FastMediaDownload.",
    intro:
      "Paste a public YouTube video link to inspect real available resolutions and formats, then download directly in MP4 or original quality.",
    platform: "youtube",
    inputPlaceholder: "Paste YouTube video URL here",
    buttonLabel: "Analyze Video",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "What resolutions are supported?",
        answer:
          "fastmediadownload displays only the real resolutions reported by YouTube for that video, including HD and adaptive streams merged via FFmpeg when available.",
      },
      {
        question: "Do I need an account or browser extension?",
        answer: "No. Everything runs directly in your browser without registration or extensions.",
      },
    ],
    relatedSlugs: ["youtube-shorts-downloader", "youtube-to-mp4", "youtube-to-mp3", "youtube-thumbnail-downloader"],
  },
  {
    slug: "youtube-shorts-downloader",
    navLabel: "Shorts Downloader",
    title: "YouTube Shorts Downloader",
    seoTitle: "YouTube Shorts Downloader — Save Public Shorts | fastmediadownload",
    metaDescription:
      "Download publicly accessible YouTube Shorts in vertical MP4 quality or extract audio to MP3. Fast, secure, no account needed.",
    intro:
      "Save publicly accessible YouTube Shorts directly from a shorts link in their real available MP4 resolution or extract the audio track.",
    platform: "youtube",
    inputPlaceholder: "Paste YouTube Shorts URL here",
    buttonLabel: "Analyze Short",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "Are YouTube Shorts saved in vertical format?",
        answer: "Yes. Original vertical aspect ratio and available resolutions from YouTube are preserved.",
      },
      {
        question: "Can I extract audio from a Short?",
        answer: "Yes. Switch to the MP3 Audio tab after inspection to convert the audio stream via FFmpeg.",
      },
    ],
    relatedSlugs: ["youtube-video-downloader", "youtube-to-mp4", "youtube-to-mp3", "instagram-reels-downloader"],
  },
  {
    slug: "youtube-thumbnail-downloader",
    navLabel: "Thumbnail Downloader",
    title: "YouTube Thumbnail Downloader",
    seoTitle: "YouTube Thumbnail Downloader — Save High-Res Thumbnails | fastmediadownload",
    metaDescription:
      "Preview and download the highest available public thumbnail image from any YouTube video or Short without extra tools.",
    intro:
      "Extract and download the highest-resolution publicly accessible thumbnail image from a YouTube video or Short.",
    platform: "youtube",
    inputPlaceholder: "Paste YouTube video or Shorts URL here",
    buttonLabel: "Get Thumbnail",
    mode: "thumbnail",
    defaultConversion: "original",
    faqs: [
      {
        question: "What thumbnail format is downloaded?",
        answer: "Thumbnails are saved in the original image format served by YouTube (typically JPG or WebP).",
      },
      {
        question: "Will this download the full video?",
        answer: "No. This page focuses strictly on previewing and saving the video thumbnail image.",
      },
    ],
    relatedSlugs: ["youtube-video-downloader", "youtube-shorts-downloader", "youtube-to-mp3"],
  },
  {
    slug: "youtube-to-mp3",
    navLabel: "YouTube to MP3",
    title: "YouTube to MP3 Converter",
    seoTitle: "YouTube to MP3 Converter — Extract Audio via FFmpeg | fastmediadownload",
    metaDescription:
      "Convert publicly accessible YouTube videos and Shorts to MP3 audio using real source audio streams and FFmpeg.",
    intro:
      "Extract audio from public YouTube videos and convert it to MP3 using the best available source audio track.",
    platform: "youtube",
    inputPlaceholder: "Paste YouTube URL to convert to MP3",
    buttonLabel: "Get MP3 Options",
    mode: "audio",
    defaultConversion: "mp3",
    faqs: [
      {
        question: "How is the MP3 bitrate chosen?",
        answer: "fastmediadownload matches the best real source audio bitrate and avoids inflating beyond 320 kbps.",
      },
      {
        question: "Does this support YouTube Music links?",
        answer: "Publicly accessible music.youtube.com links are supported when no DRM or login gate is present.",
      },
    ],
    relatedSlugs: ["youtube-video-downloader", "youtube-to-mp4", "instagram-to-mp3", "tiktok-to-mp3"],
  },
  {
    slug: "youtube-to-mp4",
    navLabel: "YouTube to MP4",
    title: "YouTube to MP4 Converter",
    seoTitle: "YouTube to MP4 Converter — Save Public Videos as MP4 | fastmediadownload",
    metaDescription:
      "Convert and download publicly accessible YouTube videos into standard MP4 files with merged audio and video streams.",
    intro:
      "Inspect a public YouTube link and save it as a compatible MP4 file with real available video quality and audio.",
    platform: "youtube",
    inputPlaceholder: "Paste YouTube URL to save as MP4",
    buttonLabel: "Convert to MP4",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "Why do some HD formats say merged audio?",
        answer:
          "YouTube serves high-resolution video and audio as separate streams. fastmediadownload merges them safely into a single MP4 via FFmpeg.",
      },
    ],
    relatedSlugs: ["youtube-video-downloader", "youtube-shorts-downloader", "youtube-to-mp3"],
  },

  // ==================== FACEBOOK ====================
  {
    slug: "facebook-video-downloader",
    navLabel: "Video Downloader",
    title: "Facebook Video Downloader",
    seoTitle: "Facebook Video Downloader – FastMediaDownload",
    metaDescription:
      "Download supported Facebook videos and Reels online. Preview available media and download supported formats.",
    intro:
      "Paste a public Facebook video or fb.watch link to inspect available formats and download in MP4 or original quality.",
    platform: "facebook",
    inputPlaceholder: "Paste Facebook video or fb.watch URL here",
    buttonLabel: "Analyze Video",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "Can I download private Facebook videos?",
        answer: "No. Only publicly accessible Facebook content without login restrictions is supported.",
      },
    ],
    relatedSlugs: ["facebook-reels-downloader", "facebook-to-mp3", "facebook-post-downloader", "facebook-photo-downloader"],
  },
  {
    slug: "facebook-reels-downloader",
    navLabel: "Reels Downloader",
    title: "Facebook Reels Downloader",
    seoTitle: "Facebook Reels Downloader — Save Public Reels | fastmediadownload",
    metaDescription:
      "Download publicly accessible Facebook Reels and /share/r/ links in MP4 format or extract MP3 audio.",
    intro:
      "Save publicly accessible Facebook Reels directly from /reel/ or /share/r/ links in original available quality.",
    platform: "facebook",
    inputPlaceholder: "Paste Facebook Reel URL here",
    buttonLabel: "Analyze Reel",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "Are /share/r/ links supported?",
        answer: "Yes. Share redirects are validated against approved Facebook domains before extraction.",
      },
    ],
    relatedSlugs: ["facebook-video-downloader", "facebook-to-mp3", "instagram-reels-downloader"],
  },
  {
    slug: "facebook-post-downloader",
    navLabel: "Post Downloader",
    title: "Facebook Post Downloader",
    seoTitle: "Facebook Post Downloader — Inspect Public Posts | fastmediadownload",
    metaDescription:
      "Inspect publicly accessible Facebook posts and /share/p/ links to download exposed videos or images.",
    intro:
      "Paste a public Facebook post or /share/p/ URL. fastmediadownload checks for downloadable public video or image media without bypassing login walls.",
    platform: "facebook",
    inputPlaceholder: "Paste Facebook post or /share/p/ URL here",
    buttonLabel: "Analyze Post",
    mode: "video",
    defaultConversion: "original",
    faqs: [
      {
        question: "Why do some /share/p/ posts return login required?",
        answer:
          "Facebook gates many personal posts behind authentication. fastmediadownload honestly reports login_required instead of bypassing access controls.",
      },
    ],
    relatedSlugs: ["facebook-video-downloader", "facebook-photo-downloader", "facebook-reels-downloader"],
  },
  {
    slug: "facebook-photo-downloader",
    navLabel: "Photo Downloader",
    title: "Facebook Photo Downloader",
    seoTitle: "Facebook Photo Downloader — Save Public Images | fastmediadownload",
    metaDescription:
      "Download publicly accessible Facebook photos and photo albums while preserving original available image formats.",
    intro:
      "Inspect publicly accessible Facebook photo or album links and download individual images or a ZIP archive when multiple images are exposed.",
    platform: "facebook",
    inputPlaceholder: "Paste Facebook photo or album URL here",
    buttonLabel: "Get Photo",
    mode: "image",
    defaultConversion: "original",
    faqs: [
      {
        question: "Are private Facebook albums supported?",
        answer: "No. Only publicly accessible image resources are downloaded.",
      },
    ],
    relatedSlugs: ["facebook-post-downloader", "facebook-profile-picture-downloader", "instagram-photo-downloader"],
  },
  {
    slug: "facebook-profile-picture-downloader",
    navLabel: "Profile Picture",
    title: "Facebook Profile Picture Downloader",
    seoTitle: "Facebook Profile Picture Downloader — Public Pages & Profiles | fastmediadownload",
    metaDescription:
      "Extract and download publicly exposed Facebook page and profile pictures or cover photos where accessible without login.",
    intro:
      "Paste a public Facebook page or profile URL to check for publicly exposed profile pictures and cover photos.",
    platform: "facebook",
    inputPlaceholder: "Paste Facebook profile or page URL here",
    buttonLabel: "Get Profile Picture",
    mode: "profile_picture",
    defaultConversion: "original",
    faqs: [
      {
        question: "Why are some personal Facebook profile pictures unavailable?",
        answer:
          "Facebook often omits personal profile images from unauthenticated public HTML or requires login. fastmediadownload never bypasses those restrictions.",
      },
    ],
    relatedSlugs: ["facebook-photo-downloader", "instagram-profile-picture-downloader", "tiktok-profile-picture-downloader"],
  },
  {
    slug: "facebook-to-mp3",
    navLabel: "Facebook to MP3",
    title: "Facebook to MP3 Converter",
    seoTitle: "Facebook to MP3 Converter — Extract Public Audio | fastmediadownload",
    metaDescription:
      "Convert publicly accessible Facebook videos and Reels into MP3 audio using FFmpeg.",
    intro:
      "Extract the audio track from publicly accessible Facebook videos and Reels and download it as MP3.",
    platform: "facebook",
    inputPlaceholder: "Paste Facebook video or Reel URL here",
    buttonLabel: "Get MP3 Options",
    mode: "audio",
    defaultConversion: "mp3",
    faqs: [
      {
        question: "How is MP3 conversion performed?",
        answer: "Audio streams are extracted and encoded to MP3 via the backend FFmpeg pipeline.",
      },
    ],
    relatedSlugs: ["facebook-video-downloader", "facebook-reels-downloader", "youtube-to-mp3"],
  },

  // ==================== INSTAGRAM ====================
  {
    slug: "instagram-reels-downloader",
    navLabel: "Reels Downloader",
    title: "Instagram Reels Downloader",
    seoTitle: "Instagram Reels Downloader – FastMediaDownload",
    metaDescription:
      "Download supported Instagram Reels, videos, images and posts online with FastMediaDownload.",
    intro:
      "Paste a public Instagram Reel URL to inspect available video formats and save it as MP4 or extract the audio to MP3.",
    platform: "instagram",
    inputPlaceholder: "Paste Instagram Reel URL here",
    buttonLabel: "Analyze Reel",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "Are private Reels supported?",
        answer: "No. Only publicly accessible Reels are supported without login.",
      },
    ],
    relatedSlugs: ["instagram-video-downloader", "instagram-to-mp3", "instagram-carousel-downloader", "facebook-reels-downloader"],
  },
  {
    slug: "instagram-video-downloader",
    navLabel: "Video Downloader",
    title: "Instagram Video Downloader",
    seoTitle: "Instagram Video Downloader — Save Public Video Posts | fastmediadownload",
    metaDescription:
      "Inspect and download publicly accessible Instagram video posts, Reels, and IGTV videos in MP4 format.",
    intro:
      "Save publicly accessible Instagram video posts and /tv/ videos in their real available resolution.",
    platform: "instagram",
    inputPlaceholder: "Paste Instagram video post URL here",
    buttonLabel: "Analyze Video",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "What if a post only contains images?",
        answer:
          "fastmediadownload detects image-only posts automatically and displays image download options instead of failing with a video-format error.",
      },
    ],
    relatedSlugs: ["instagram-reels-downloader", "instagram-photo-downloader", "instagram-to-mp3"],
  },
  {
    slug: "instagram-photo-downloader",
    navLabel: "Photo Downloader",
    title: "Instagram Photo Downloader",
    seoTitle: "Instagram Photo Downloader — Save Public Image Posts | fastmediadownload",
    metaDescription:
      "Download publicly accessible single-photo Instagram posts in their highest available image format without FFmpeg re-encoding.",
    intro:
      "Paste a public Instagram post link to preview and download accessible photos in original available quality.",
    platform: "instagram",
    inputPlaceholder: "Paste Instagram photo post URL here",
    buttonLabel: "Get Photo",
    mode: "image",
    defaultConversion: "original",
    faqs: [
      {
        question: "Are images converted to MP4 or re-encoded?",
        answer: "No. Images are streamed directly in their original accessible format (JPG, PNG, or WebP).",
      },
    ],
    relatedSlugs: ["instagram-carousel-downloader", "instagram-profile-picture-downloader", "instagram-post-downloader"],
  },
  {
    slug: "instagram-carousel-downloader",
    navLabel: "Carousel Downloader",
    title: "Instagram Carousel Downloader",
    seoTitle: "Instagram Carousel Downloader — Individual & ZIP Downloads | fastmediadownload",
    metaDescription:
      "Extract publicly accessible Instagram carousel posts with individual previews, per-item downloads, and ZIP archive support.",
    intro:
      "Inspect public multi-photo and mixed-media Instagram carousels, preview every accessible slide, and download individually or as a ZIP archive.",
    platform: "instagram",
    inputPlaceholder: "Paste Instagram carousel URL here",
    buttonLabel: "Get Carousel",
    mode: "carousel",
    defaultConversion: "original",
    faqs: [
      {
        question: "Can I download all carousel images at once?",
        answer: "Yes. Multi-image carousels include a disk-backed Download All (ZIP) button.",
      },
    ],
    relatedSlugs: ["instagram-photo-downloader", "instagram-post-downloader", "tiktok-slideshow-downloader"],
  },
  {
    slug: "instagram-post-downloader",
    navLabel: "Post Downloader",
    title: "Instagram Post Downloader",
    seoTitle: "Instagram Post Downloader — Photos, Carousels & Videos | fastmediadownload",
    metaDescription:
      "Inspect and download publicly accessible Instagram /p/ posts — single photos, carousels, videos, and mixed media.",
    intro:
      "Paste any public Instagram /p/ or /share/p/ URL. fastmediadownload automatically detects whether it is a photo, carousel, or video post.",
    platform: "instagram",
    inputPlaceholder: "Paste Instagram post URL here",
    buttonLabel: "Analyze Post",
    mode: "video",
    defaultConversion: "original",
    faqs: [
      {
        question: "Does this handle both image and video posts?",
        answer: "Yes. Image-only posts show image previews and ZIP options; video posts show MP4 and MP3 options.",
      },
    ],
    relatedSlugs: ["instagram-photo-downloader", "instagram-carousel-downloader", "instagram-reels-downloader"],
  },
  {
    slug: "instagram-profile-picture-downloader",
    navLabel: "Profile Picture",
    title: "Instagram Profile Picture Downloader",
    seoTitle: "Instagram Profile Picture Downloader — Public Avatars | fastmediadownload",
    metaDescription:
      "Download publicly accessible Instagram profile pictures in the best available resolution. No login or account needed.",
    intro:
      "Download publicly accessible Instagram profile pictures in the best available resolution.",
    platform: "instagram",
    inputPlaceholder: "Paste Instagram profile URL here",
    buttonLabel: "Get Profile Picture",
    mode: "profile_picture",
    defaultConversion: "original",
    faqs: [
      {
        question: "Can I download a private Instagram profile picture?",
        answer:
          "No. Private profiles are detected and return a clear privacy restriction message. fastmediadownload never bypasses Instagram privacy controls.",
      },
      {
        question: "Does this download posts from the profile?",
        answer: "No. Only the publicly exposed profile picture is inspected and downloaded.",
      },
    ],
    relatedSlugs: ["instagram-photo-downloader", "facebook-profile-picture-downloader", "tiktok-profile-picture-downloader"],
  },
  {
    slug: "instagram-to-mp3",
    navLabel: "Instagram to MP3",
    title: "Instagram to MP3 Converter",
    seoTitle: "Instagram to MP3 Converter — Extract Reel Audio | fastmediadownload",
    metaDescription:
      "Extract audio from publicly accessible Instagram Reels and video posts into MP3 format via FFmpeg.",
    intro:
      "Paste a public Instagram Reel or video post link to extract its audio track and save it as an MP3 file.",
    platform: "instagram",
    inputPlaceholder: "Paste Instagram Reel or video URL here",
    buttonLabel: "Get MP3 Options",
    mode: "audio",
    defaultConversion: "mp3",
    faqs: [
      {
        question: "Are /reels/audio/ pages supported directly?",
        answer: "No. Paste a public Reel URL containing that audio and select the MP3 Audio tab.",
      },
    ],
    relatedSlugs: ["instagram-reels-downloader", "instagram-video-downloader", "youtube-to-mp3"],
  },

  // ==================== TIKTOK ====================
  {
    slug: "tiktok-video-downloader",
    navLabel: "Video Downloader",
    title: "TikTok Video Downloader",
    seoTitle: "TikTok Video Downloader — Save Public Videos | fastmediadownload",
    metaDescription:
      "Inspect and download publicly accessible TikTok videos and short links (vm.tiktok.com, vt.tiktok.com) in MP4 format.",
    intro:
      "Paste a public TikTok video or short share link to inspect available formats and download in MP4 or original quality.",
    platform: "tiktok",
    inputPlaceholder: "Paste TikTok video URL here",
    buttonLabel: "Analyze Video",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "Are watermark-free videos guaranteed?",
        answer: "fastmediadownload only labels a stream watermark-free when the source metadata explicitly provides one.",
      },
    ],
    relatedSlugs: ["tiktok-to-mp3", "tiktok-photo-downloader", "tiktok-slideshow-downloader", "tiktok-profile-picture-downloader"],
  },
  {
    slug: "tiktok-photo-downloader",
    navLabel: "Photo Downloader",
    title: "TikTok Photo Downloader",
    seoTitle: "TikTok Photo Downloader — Save Public Photo Posts | fastmediadownload",
    metaDescription:
      "Download publicly accessible TikTok photo-mode posts in their original accessible image format.",
    intro:
      "Inspect public TikTok /photo/ posts to preview and download individual photo-mode images without confusing them with video thumbnails.",
    platform: "tiktok",
    inputPlaceholder: "Paste TikTok photo post URL here",
    buttonLabel: "Get Photo",
    mode: "image",
    defaultConversion: "original",
    faqs: [
      {
        question: "Does this mistake video thumbnails for photo posts?",
        answer: "No. Only actual photo-mode imagePost slides are extracted.",
      },
    ],
    relatedSlugs: ["tiktok-slideshow-downloader", "tiktok-video-downloader", "instagram-photo-downloader"],
  },
  {
    slug: "tiktok-slideshow-downloader",
    navLabel: "Slideshow Downloader",
    title: "TikTok Slideshow Downloader",
    seoTitle: "TikTok Slideshow Downloader — Individual & ZIP Images | fastmediadownload",
    metaDescription:
      "Download multi-image TikTok slideshows and photo carousels individually or all at once as a ZIP archive.",
    intro:
      "Extract every publicly accessible slide from a TikTok photo-mode slideshow and download individually or together as a ZIP archive.",
    platform: "tiktok",
    inputPlaceholder: "Paste TikTok slideshow URL here",
    buttonLabel: "Get Slideshow",
    mode: "carousel",
    defaultConversion: "original",
    faqs: [
      {
        question: "How are multi-slide ZIP files created?",
        answer: "Images are streamed sequentially into a disk-backed ZIP archive with bounded memory usage.",
      },
    ],
    relatedSlugs: ["tiktok-photo-downloader", "instagram-carousel-downloader", "tiktok-video-downloader"],
  },
  {
    slug: "tiktok-profile-picture-downloader",
    navLabel: "Profile Picture",
    title: "TikTok Profile Picture Downloader",
    seoTitle: "TikTok Profile Picture Downloader — Creator Avatars | fastmediadownload",
    metaDescription:
      "Preview and download publicly accessible TikTok creator profile pictures in the largest available resolution.",
    intro:
      "Paste a public TikTok profile URL (@username) to preview and download the creator's largest publicly available avatar.",
    platform: "tiktok",
    inputPlaceholder: "Paste TikTok profile URL (@username) here",
    buttonLabel: "Get Profile Picture",
    mode: "profile_picture",
    defaultConversion: "original",
    faqs: [
      {
        question: "Does this scrape creator videos or follower counts?",
        answer: "No. Only the publicly exposed profile picture and display name are requested.",
      },
    ],
    relatedSlugs: ["tiktok-video-downloader", "instagram-profile-picture-downloader", "facebook-profile-picture-downloader"],
  },
  {
    slug: "tiktok-to-mp3",
    navLabel: "TikTok to MP3",
    title: "TikTok to MP3 Converter",
    seoTitle: "TikTok to MP3 Converter — Extract Public Audio | fastmediadownload",
    metaDescription:
      "Convert publicly accessible TikTok videos to MP3 audio using FFmpeg. Fast, simple, no account required.",
    intro:
      "Paste a public TikTok video link to extract its audio track and save it as an MP3 file.",
    platform: "tiktok",
    inputPlaceholder: "Paste TikTok video URL here",
    buttonLabel: "Get MP3 Options",
    mode: "audio",
    defaultConversion: "mp3",
    faqs: [
      {
        question: "Are short vm.tiktok.com and vt.tiktok.com links supported?",
        answer: "Yes. Redirects are validated against approved TikTok domains before audio extraction.",
      },
    ],
    relatedSlugs: ["tiktok-video-downloader", "youtube-to-mp3", "instagram-to-mp3"],
  },
  // ==================== TWITTER / X ====================
  {
    slug: "twitter-video-downloader",
    navLabel: "Video Downloader",
    title: "X (Twitter) Video Downloader",
    seoTitle: "X (Twitter) Video Downloader – FastMediaDownload",
    metaDescription:
      "Download supported videos, images and GIFs from public X (Twitter) posts using FastMediaDownload.",
    intro:
      "Paste a public x.com or twitter.com post URL to inspect available videos, GIFs, images, and multi-media items and save supported formats.",
    platform: "twitter",
    inputPlaceholder: "Paste X (Twitter) post URL here",
    buttonLabel: "Inspect X Post",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "Which X / Twitter URL formats are supported?",
        answer:
          "Standard public status links from x.com, twitter.com, and mobile.twitter.com are supported when the media is publicly accessible without login.",
      },
      {
        question: "Can I download GIFs and images from X posts?",
        answer:
          "Yes. When a public post contains images or GIFs, FastMediaDownload detects the media type and exposes available download options.",
      },
      {
        question: "Are protected or private accounts supported?",
        answer:
          "No. FastMediaDownload only processes publicly accessible posts and does not bypass privacy or authentication restrictions.",
      },
    ],
    relatedSlugs: ["reddit-video-downloader", "youtube-video-downloader", "instagram-reels-downloader"],
  },
  // ==================== REDDIT ====================
  {
    slug: "reddit-video-downloader",
    navLabel: "Video & Image Downloader",
    title: "Reddit Video & Image Downloader",
    seoTitle: "Reddit Video & Image Downloader – FastMediaDownload",
    metaDescription:
      "Download supported Reddit videos, images and gallery posts. Preview available media with FastMediaDownload.",
    intro:
      "Paste a public Reddit post, share (/s/), or redd.it URL to inspect videos (with FFmpeg audio merging when available), single images, GIFs, and multi-image galleries.",
    platform: "reddit",
    inputPlaceholder: "Paste Reddit post or share URL here",
    buttonLabel: "Inspect Reddit Post",
    mode: "video",
    defaultConversion: "mp4",
    faqs: [
      {
        question: "Does FastMediaDownload merge Reddit video and audio?",
        answer:
          "Yes. When Reddit exposes separate video and audio streams for a public post, FFmpeg merges them into a playable MP4 file.",
      },
      {
        question: "Are Reddit /s/ share links and redd.it URLs supported?",
        answer:
          "Yes. Share links and short URLs are safely resolved to the canonical post URL with per-hop domain and DNS validation.",
      },
      {
        question: "Can I download Reddit galleries?",
        answer:
          "Yes. Supported multi-image galleries display each image individually and offer a ZIP archive download when multiple items are available.",
      },
    ],
    relatedSlugs: ["twitter-video-downloader", "pinterest-video-downloader", "facebook-video-downloader"],
  },
  // ==================== PINTEREST ====================
  {
    slug: "pinterest-video-downloader",
    navLabel: "Video & Image Downloader",
    title: "Pinterest Video & Image Downloader",
    seoTitle: "Pinterest Video & Image Downloader – FastMediaDownload",
    metaDescription:
      "Download supported Pinterest videos and images from public pins using FastMediaDownload.",
    intro:
      "Paste a public Pinterest pin or pin.it short link to preview and download publicly accessible images and video pins in the best exposed resolution.",
    platform: "pinterest",
    inputPlaceholder: "Paste Pinterest pin or pin.it URL here",
    buttonLabel: "Inspect Pin",
    mode: "video",
    defaultConversion: "original",
    faqs: [
      {
        question: "Are pin.it short links supported?",
        answer:
          "Yes. pin.it links are safely resolved through Pinterest's redirect endpoint with strict allowlist and DNS validation.",
      },
      {
        question: "Do you download original-quality Pinterest images?",
        answer:
          "When Pinterest exposes a verified original image URL, FastMediaDownload selects it. If only a resized resolution is publicly exposed, that actual resolution is shown.",
      },
      {
        question: "Are private boards or login-gated pins supported?",
        answer:
          "No. Only publicly accessible pins are supported; private boards and login restrictions are never bypassed.",
      },
    ],
    relatedSlugs: ["instagram-reels-downloader", "reddit-video-downloader", "twitter-video-downloader"],
  },
];

export const TOOL_PAGES_BY_SLUG: Record<string, ToolPageConfig> = Object.fromEntries(
  TOOL_PAGES.map((tool) => [tool.slug, tool])
);

export const TOOL_GROUPS: { platform: Platform; label: string; tools: ToolPageConfig[] }[] = [
  {
    platform: "youtube",
    label: "YouTube",
    tools: TOOL_PAGES.filter((t) => t.platform === "youtube"),
  },
  {
    platform: "facebook",
    label: "Facebook",
    tools: TOOL_PAGES.filter((t) => t.platform === "facebook"),
  },
  {
    platform: "instagram",
    label: "Instagram",
    tools: TOOL_PAGES.filter((t) => t.platform === "instagram"),
  },
  {
    platform: "tiktok",
    label: "TikTok",
    tools: TOOL_PAGES.filter((t) => t.platform === "tiktok"),
  },
  {
    platform: "twitter",
    label: "X",
    tools: TOOL_PAGES.filter((t) => t.platform === "twitter"),
  },
  {
    platform: "reddit",
    label: "Reddit",
    tools: TOOL_PAGES.filter((t) => t.platform === "reddit"),
  },
  {
    platform: "pinterest",
    label: "Pinterest",
    tools: TOOL_PAGES.filter((t) => t.platform === "pinterest"),
  },
];

export function getToolPageBySlug(slug: string): ToolPageConfig {
  const tool = TOOL_PAGES_BY_SLUG[slug];
  if (!tool) {
    throw new Error(`Unknown tool page slug: ${slug}`);
  }
  return tool;
}

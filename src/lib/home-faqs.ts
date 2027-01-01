export interface FaqEntry {
  question: string;
  answer: string;
}

export const HOME_FAQS: FaqEntry[] = [
  {
    question: "Do I need an account or login?",
    answer:
      "No. fastmediadownload is completely public. You never need to create an account, log in, or provide platform credentials. IP-based rate limiting keeps the service responsive for everyone.",
  },
  {
    question: "Why aren't certain private or restricted links available?",
    answer:
      "Only publicly accessible media is supported. fastmediadownload does not bypass authentication, private-account settings, age gates, regional blocks, or DRM protections.",
  },
  {
    question: "Why do different videos show different resolutions?",
    answer:
      "We never hardcode or fabricate quality options. You only see the exact resolutions, containers, and audio tracks reported by the source media.",
  },
  {
    question: "How long are downloaded files kept on the server?",
    answer:
      "Generated media files and cached thumbnails are stored temporarily with opaque random tokens and automatically deleted after their short expiry window.",
  },
  {
    question: "Can I extract just the audio as MP3?",
    answer:
      "Yes. When the source provides an accessible audio or video stream (such as YouTube videos, Facebook Reels, Instagram Reels, or TikTok videos), choose the MP3 Audio tab to convert it with FFmpeg. Standalone Instagram audio-page URLs (/reels/audio/...) do not expose downloadable media directly.",
  },
  {
    question: "Are TikTok photo posts and image-only posts supported?",
    answer:
      "fastmediadownload only shows downloadable options when the extraction engine can legitimately access the underlying media. Public TikTok videos and short links are supported; photo slideshows, static image-only Facebook posts, and login-gated Instagram items may be unavailable.",
  },
];

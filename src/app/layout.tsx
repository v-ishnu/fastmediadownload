import type { Metadata } from "next";
import { Outfit, Plus_Jakarta_Sans } from "next/font/google";
import { GoogleAdSenseScript } from "@/components/ads/GoogleAdSense";
import { ThemeProvider } from "@/components/ThemeProvider";
import "./globals.css";

const outfit = Outfit({
  subsets: ["latin"],
  weight: ["500", "600", "700", "800"],
  variable: "--font-outfit",
  display: "swap",
});

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-plus-jakarta",
  display: "swap",
});

const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://fastmediadownload.local").replace(/\/$/, "");

const THEME_INIT_SCRIPT = `(function(){try{var t=localStorage.getItem('fastmediadownload-theme')||'system';var d=t==='dark'||(t==='system'&&window.matchMedia('(prefers-color-scheme: dark)').matches);if(d){document.documentElement.classList.add('dark');}else{document.documentElement.classList.remove('dark');}}catch(e){}})();`;

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: "fastmediadownload — Online Video Downloader & Media Utility",
  description:
    "Online video downloader for publicly accessible YouTube, Facebook, Instagram, and TikTok videos, Reels, Shorts, photos, thumbnails, and MP3 audio. No account required.",
  openGraph: {
    type: "website",
    title: "fastmediadownload — Online Video Downloader & Media Utility",
    description:
      "Inspect and download publicly accessible YouTube, Facebook, Instagram, and TikTok videos, Reels, Shorts, thumbnails, photos, and MP3 audio.",
  },
  twitter: {
    card: "summary_large_image",
    title: "fastmediadownload — Online Video Downloader & Media Utility",
    description:
      "Inspect and download publicly accessible YouTube, Facebook, Instagram, and TikTok media.",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${outfit.variable} ${plusJakarta.variable}`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="font-sans">
        <GoogleAdSenseScript />
        <ThemeProvider>{children}</ThemeProvider>
      </body>
    </html>
  );
}

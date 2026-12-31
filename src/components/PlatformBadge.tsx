import type { Platform } from "@/types/media";
import { getPlatformLabel } from "@/lib/platform";

interface PlatformBadgeProps {
  platform: Platform;
  suffix?: string;
  size?: "sm" | "md";
}

const STYLES: Record<Platform, { bg: string; text: string; dot: string; border: string }> = {
  youtube: {
    bg: "bg-red-50 dark:bg-red-950/50",
    text: "text-red-700 dark:text-red-300",
    dot: "bg-red-600 dark:bg-red-400",
    border: "border-red-200/80 dark:border-red-900/80",
  },
  facebook: {
    bg: "bg-blue-50 dark:bg-blue-950/50",
    text: "text-blue-700 dark:text-blue-300",
    dot: "bg-blue-600 dark:bg-blue-400",
    border: "border-blue-200/80 dark:border-blue-900/80",
  },
  instagram: {
    bg: "bg-fuchsia-50 dark:bg-fuchsia-950/50",
    text: "text-fuchsia-700 dark:text-fuchsia-300",
    dot: "bg-fuchsia-600 dark:bg-fuchsia-400",
    border: "border-fuchsia-200/80 dark:border-fuchsia-900/80",
  },
  tiktok: {
    bg: "bg-zinc-100 dark:bg-zinc-800/80",
    text: "text-zinc-900 dark:text-zinc-100",
    dot: "bg-cyan-500 dark:bg-cyan-400",
    border: "border-zinc-300/80 dark:border-zinc-700",
  },
  twitter: {
    bg: "bg-sky-50 dark:bg-sky-950/50",
    text: "text-sky-700 dark:text-sky-300",
    dot: "bg-sky-500 dark:bg-sky-400",
    border: "border-sky-200/80 dark:border-sky-900/80",
  },
  reddit: {
    bg: "bg-orange-50 dark:bg-orange-950/50",
    text: "text-orange-700 dark:text-orange-300",
    dot: "bg-orange-500 dark:bg-orange-400",
    border: "border-orange-200/80 dark:border-orange-900/80",
  },
  pinterest: {
    bg: "bg-rose-50 dark:bg-rose-950/50",
    text: "text-rose-700 dark:text-rose-300",
    dot: "bg-rose-600 dark:bg-rose-400",
    border: "border-rose-200/80 dark:border-rose-900/80",
  },
};

export function PlatformBadge({ platform, suffix, size = "sm" }: PlatformBadgeProps) {
  const style = STYLES[platform];
  const padding = size === "sm" ? "px-2.5 py-1 text-xs" : "px-3 py-1 text-xs";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-medium ${style.bg} ${style.text} ${style.border} ${padding}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
      <span>{getPlatformLabel(platform)}</span>
      {suffix ? <span className="opacity-70">· {suffix}</span> : null}
    </span>
  );
}

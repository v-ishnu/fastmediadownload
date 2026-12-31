import { Cpu, Gauge, Lock, ShieldCheck, SlidersHorizontal, Trash2 } from "@/components/icons/VuesaxIcon";

const FEATURES = [
  {
    icon: ShieldCheck,
    title: "No account required",
    description: "Completely public tool with zero sign-ups, passwords, cookies, or tracking profiles.",
  },
  {
    icon: SlidersHorizontal,
    title: "Real source formats",
    description: "Displays only resolutions, containers, and audio tracks genuinely provided by the source.",
  },
  {
    icon: Cpu,
    title: "FFmpeg conversion",
    description: "Fast stream remuxing, MP4 finalization, adaptive stream merging, and MP3 audio extraction.",
  },
  {
    icon: Lock,
    title: "SSRF & abuse protection",
    description: "Domain allowlisting, DNS/private-IP blocking, IP rate limiting, and signed temp tokens.",
  },
  {
    icon: Gauge,
    title: "Streaming downloads",
    description: "Background job processing and chunked file streaming keep memory usage low and reliable.",
  },
  {
    icon: Trash2,
    title: "Automatic cleanup",
    description: "Temporary media and thumbnails expire automatically and are removed on a background schedule.",
  },
];

export function FeaturesSection() {
  return (
    <section id="features" className="bg-[var(--forest)] text-white">
      <div className="mx-auto max-w-5xl px-4 py-18 sm:px-6 sm:py-22">
        <div className="mx-auto max-w-2xl text-center">
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#c4b5fd]">
            Built for reliability
          </p>
          <h2 className="mt-2.5 text-2xl font-bold tracking-tight text-white sm:text-[34px]">
            Engineered to be fast, safe, and honest
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-white/70 sm:text-[15px]">
            Clean single-backend architecture with strict security boundaries and automatic cleanup.
          </p>
        </div>

        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <div
                key={feat.title}
                className="rounded-2xl border border-white/10 bg-[var(--forest-deep)]/65 p-5"
              >
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#c4b5fd]/15 text-[#c4b5fd]">
                  <Icon className="h-4 w-4" />
                </span>
                <h3 className="mt-4 text-sm font-semibold text-white">{feat.title}</h3>
                <p className="mt-1.5 text-[13px] leading-relaxed text-white/68">{feat.description}</p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

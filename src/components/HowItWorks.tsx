import { ArrowDownToLine, ArrowUp, Link2, ShieldCheck, Sparkles } from "@/components/icons/VuesaxIcon";

const STEPS = [
  {
    step: "01",
    icon: Link2,
    title: "Copy the link",
    description:
      "Copy any public YouTube, Facebook, Instagram, TikTok, X, Reddit, or Pinterest link from your browser or app.",
  },
  {
    step: "02",
    icon: Sparkles,
    title: "Paste it above",
    description:
      "Drop your link into the input bar. Platform and real available resolutions, images, or audio tracks load automatically.",
  },
  {
    step: "03",
    icon: ArrowDownToLine,
    title: "Save your media",
    description:
      "Choose MP4, MP3, or original image quality and stream it straight to your device. Temporary files auto-expire.",
  },
];

export function HowItWorks() {
  return (
    <section id="how-it-works" className="border-b border-[var(--border)] bg-[var(--bg)]">
      <div className="mx-auto max-w-5xl px-4 py-16 sm:px-6 sm:py-22">
        {/* Reference-style split header */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[var(--lime-ink)]">
              Easy by design
            </p>
            <h2 className="mt-2 text-2xl font-bold tracking-tight text-[var(--fg)] sm:text-[34px]">
              Three steps. That&apos;s it.
            </h2>
          </div>
          <p className="max-w-sm text-sm leading-relaxed text-[var(--fg-muted)]">
            fastmediadownload keeps saving public media simple, private, and completely free — no extensions or sign-ups.
          </p>
        </div>

        {/* 3 cards with pale lime icon tiles & faint watermark numbers */}
        <div className="mt-10 grid gap-4 md:grid-cols-3">
          {STEPS.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.step}
                className="relative overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-xs"
              >
                <span
                  aria-hidden="true"
                  className="pointer-events-none absolute top-3 right-5 select-none font-bold text-[44px] leading-none tracking-tight text-[var(--fg)]/[0.06]"
                >
                  {item.step}
                </span>
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--surface-2)] text-[var(--fg)]">
                  <Icon className="h-4 w-4" strokeWidth={1.6} />
                </span>
                <h3 className="mt-6 text-base font-bold text-[var(--fg)]">{item.title}</h3>
                <p className="mt-2 text-[13.5px] leading-relaxed text-[var(--fg-muted)]">{item.description}</p>
              </div>
            );
          })}
        </div>

        {/* Signature dark forest-green "Private by default" banner */}
        <div className="mt-6 flex flex-col items-center justify-between gap-4 rounded-2xl bg-[var(--forest)] px-6 py-5 text-white sm:flex-row sm:px-7">
          <div className="flex flex-col items-center gap-3 text-center sm:flex-row sm:text-left">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white/10 text-[#c4b5fd]">
              <ShieldCheck className="h-5 w-5" />
            </span>
            <div>
              <p className="text-sm font-semibold text-white">Private by default</p>
              <p className="text-xs text-white/70">
                We don&apos;t store your links or keep downloaded media. Files expire automatically.
              </p>
            </div>
          </div>
          <a
            href="#top"
            className="inline-flex shrink-0 items-center gap-1.5 text-xs font-semibold text-[#c4b5fd] transition-opacity hover:opacity-85"
          >
            <span>Back to top</span>
            <ArrowUp className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>
    </section>
  );
}

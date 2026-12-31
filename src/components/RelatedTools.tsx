import Link from "next/link";
import { ArrowRight } from "@/components/icons/VuesaxIcon";

import { PLATFORM_DISPLAY_NAMES, TOOL_PAGES_BY_SLUG } from "@/lib/tool-pages";

interface RelatedToolsProps {
  slugs: string[];
}

export function RelatedTools({ slugs }: RelatedToolsProps) {
  const tools = slugs.map((s) => TOOL_PAGES_BY_SLUG[s]).filter(Boolean);
  if (tools.length === 0) return null;

  return (
    <section aria-label="Related tools" className="mx-auto max-w-4xl px-4 py-12 sm:px-6">
      <h2 className="text-lg font-semibold tracking-tight text-[var(--fg)]">
        Related Downloaders
      </h2>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {tools.map((tool) => (
          <Link
            key={tool.slug}
            href={`/${tool.slug}`}
            className="group flex flex-col justify-between rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4 transition-colors hover:border-[var(--accent)]/50 hover:bg-[var(--surface-2)]"
          >
            <div>
              <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-muted)]">
                {PLATFORM_DISPLAY_NAMES[tool.platform]}
              </p>
              <p className="mt-1 text-sm font-semibold text-[var(--fg)]">
                {tool.navLabel}
              </p>
            </div>
            <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-[var(--lime-ink)]">
              Open tool
              <ArrowRight className="h-3 w-3" />
            </span>
          </Link>
        ))}
      </div>
    </section>
  );
}

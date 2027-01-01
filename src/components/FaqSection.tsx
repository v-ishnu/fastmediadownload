"use client";

import { useState } from "react";
import { ChevronDown } from "@/components/icons/VuesaxIcon";
import { HOME_FAQS } from "@/lib/home-faqs";

export function FaqSection() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  return (
    <section id="faq" className="border-t border-[var(--border)] bg-[var(--bg-alt)]">
      <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6 sm:py-20">
        <div className="text-center">
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[var(--lime-ink)]">
            FAQ
          </p>
          <h2 className="mt-2 text-2xl font-bold tracking-tight text-[var(--fg)] sm:text-[32px]">
            Frequently asked questions
          </h2>
        </div>

        <div className="mt-8 divide-y divide-[var(--border)] overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--bg)]">
          {HOME_FAQS.map((item, idx) => {
            const isOpen = openIndex === idx;
            return (
              <div key={item.question}>
                <button
                  type="button"
                  onClick={() => setOpenIndex(isOpen ? null : idx)}
                  aria-expanded={isOpen}
                  className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-sm font-medium text-[var(--fg)] transition-colors hover:bg-[var(--surface-2)] sm:text-[15px]"
                >
                  <span>{item.question}</span>
                  <ChevronDown
                    className={`h-4 w-4 shrink-0 text-[var(--fg-muted)] transition-transform ${
                      isOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>
                {isOpen ? (
                  <div className="px-5 pb-4 text-sm leading-relaxed text-[var(--fg-muted)]">
                    {item.answer}
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

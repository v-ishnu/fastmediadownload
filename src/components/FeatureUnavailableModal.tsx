"use client";

import { useEffect } from "react";
import { Clock, Wrench, X } from "@/components/icons/VuesaxIcon";

interface FeatureUnavailableModalProps {
  open: boolean;
  mode: "disabled" | "maintenance";
  featureName?: string;
  customMessage?: string | null;
  onClose: () => void;
}

export function FeatureUnavailableModal({
  open,
  mode,
  featureName,
  customMessage,
  onClose,
}: FeatureUnavailableModalProps) {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const isMaintenance = mode === "maintenance";
  const heading = isMaintenance
    ? "Temporarily unavailable"
    : "This feature is currently under development";
  const body = isMaintenance
    ? customMessage || "We're making improvements to this feature. Please try again later."
    : "We're working on improving this functionality. Please check back soon.";

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="feature-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 text-[var(--fg)] shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4">
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[var(--surface-2)] text-[var(--fg)]">
            {isMaintenance ? <Clock className="h-5 w-5" /> : <Wrench className="h-5 w-5" />}
          </span>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1.5 text-[var(--fg-muted)] transition-colors hover:bg-[var(--surface-2)] hover:text-[var(--fg)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <h2 id="feature-modal-title" className="mt-4 text-lg font-semibold leading-snug text-[var(--fg)]">
          {heading}
        </h2>
        {featureName ? (
          <p className="mt-1 text-xs font-medium text-[var(--lime-ink)]">{featureName}</p>
        ) : null}
        <p className="mt-2.5 text-sm leading-relaxed text-[var(--fg-muted)]">{body}</p>

        <button
          type="button"
          onClick={onClose}
          className="mt-6 inline-flex w-full items-center justify-center rounded-xl bg-[var(--accent)] px-4 py-2.5 text-sm font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)]"
        >
          Got it
        </button>
      </div>
    </div>
  );
}

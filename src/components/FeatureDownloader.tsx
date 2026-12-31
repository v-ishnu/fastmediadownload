"use client";

import { FormEvent, useRef, useState } from "react";
import { AlertCircle, ClipboardPaste, Download, Image as ImageIcon, Loader2, Search, X } from "@/components/icons/VuesaxIcon";

import { ApiError, inspectMedia, resolveApiUrl } from "@/lib/api";
import { fetchPublicFeatures, SLUG_TO_FEATURE_KEY } from "@/lib/features";
import { detectPlatformFromInput, getPlatformLabel } from "@/lib/platform";
import type { ToolPageConfig } from "@/lib/tool-pages";
import type { InspectResponse } from "@/types/media";
import { FeatureUnavailableModal } from "./FeatureUnavailableModal";
import { MediaResults } from "./MediaResults";

interface FeatureDownloaderProps {
  config: ToolPageConfig;
}

export function FeatureDownloader({ config }: FeatureDownloaderProps) {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<InspectResponse | null>(null);
  const [unavailableModal, setUnavailableModal] = useState<{
    mode: "disabled" | "maintenance";
    message?: string | null;
  } | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const detected = detectPlatformFromInput(url);
  const isWrongPlatform = detected !== null && detected.platform !== config.platform;

  const handlePaste = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        setUrl(text.trim());
        setError(null);
      }
      inputRef.current?.focus();
    } catch {
      inputRef.current?.focus();
    }
  };

  const handleClear = () => {
    setUrl("");
    setError(null);
    setResult(null);
    abortRef.current?.abort();
    inputRef.current?.focus();
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const trimmed = url.trim();
    if (!trimmed) {
      setError(`Please paste a public ${getPlatformLabel(config.platform)} URL.`);
      return;
    }

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);
    setResult(null);

    // Refresh feature availability right before initiating extraction
    const featureKey = SLUG_TO_FEATURE_KEY[config.slug];
    if (featureKey) {
      const features = await fetchPublicFeatures();
      const matched = features.find((f) => f.key === featureKey);
      if (matched && matched.status !== "enabled") {
        setLoading(false);
        setUnavailableModal({
          mode: matched.status === "maintenance" ? "maintenance" : "disabled",
          message: matched.maintenance_message,
        });
        return;
      }
    }

    try {
      const data = await inspectMedia(trimmed, controller.signal);
      setResult(data);
    } catch (err) {
      if ((err as Error).name === "AbortError") return;
      if (err instanceof ApiError) {
        if (err.code === "FEATURE_UNDER_DEVELOPMENT") {
          setUnavailableModal({ mode: "disabled" });
        } else if (err.code === "FEATURE_MAINTENANCE") {
          setUnavailableModal({ mode: "maintenance", message: err.message });
        } else {
          setError(err.message);
        }
      } else {
        setError("Could not reach the fastmediadownload backend. Please verify the API server is running.");
      }
    } finally {
      setLoading(false);
    }
  };

  const thumbnailSrc = result?.thumbnail?.url ? resolveApiUrl(result.thumbnail.url) : null;
  const thumbnailDownloadSrc = thumbnailSrc
    ? `${thumbnailSrc}${thumbnailSrc.includes("?") ? "&" : "?"}download=true`
    : null;

  return (
    <div className="mx-auto max-w-4xl px-4 sm:px-6">
      <form
        onSubmit={handleSubmit}
        className="mt-6 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-2 shadow-xs transition-shadow focus-within:border-[var(--accent)] focus-within:shadow-sm"
      >
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
          <div className="relative flex flex-1 items-center">
            <Search className="pointer-events-none absolute left-3.5 h-4 w-4 text-[var(--fg-muted)]" />
            <input
              ref={inputRef}
              type="url"
              value={url}
              onChange={(e) => {
                setUrl(e.target.value);
                if (error) setError(null);
              }}
              placeholder={config.inputPlaceholder}
              aria-label={config.title}
              className="w-full rounded-xl bg-transparent py-3 pr-20 pl-10 text-sm text-[var(--fg)] placeholder:text-[var(--fg-muted)] focus:outline-none sm:text-[15px]"
              autoComplete="off"
              spellCheck={false}
            />
            <div className="absolute right-2 flex items-center gap-1">
              {url ? (
                <button
                  type="button"
                  onClick={handleClear}
                  aria-label="Clear URL"
                  className="rounded-lg p-1.5 text-[var(--fg-muted)] transition-colors hover:bg-[var(--surface-2)] hover:text-[var(--fg)]"
                >
                  <X className="h-4 w-4" />
                </button>
              ) : null}
              <button
                type="button"
                onClick={handlePaste}
                className="inline-flex items-center gap-1 rounded-lg border border-[var(--border)] bg-[var(--surface-2)] px-2.5 py-1 text-xs font-medium text-[var(--fg-muted)] transition-colors hover:text-[var(--fg)]"
              >
                <ClipboardPaste className="h-3.5 w-3.5" />
                Paste
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-[var(--accent)] px-5 py-3 text-sm font-semibold text-[var(--accent-fg)] shadow-xs transition-colors hover:bg-[var(--accent-hover)] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Inspecting...</span>
              </>
            ) : (
              <span>{config.buttonLabel}</span>
            )}
          </button>
        </div>
      </form>

      {isWrongPlatform ? (
        <p className="mt-2.5 text-xs text-[var(--warning-fg)]">
          This looks like a {detected.label} URL, while this page is for {getPlatformLabel(config.platform)}. You can still submit it — fastmediadownload will detect the platform automatically.
        </p>
      ) : null}

      {error ? (
        <div
          role="alert"
          className="mt-4 flex items-start gap-2.5 rounded-xl border border-[var(--danger-border)] bg-[var(--danger-bg)] px-4 py-3 text-sm text-[var(--danger-fg)]"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      ) : null}

      {/* Thumbnail-only dedicated result view */}
      {result && config.mode === "thumbnail" ? (
        <section
          aria-label="Thumbnail result"
          className="mt-8 overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 text-[var(--fg)] shadow-sm sm:p-6"
        >
          <h2 className="text-lg font-semibold text-[var(--fg)]">{result.title}</h2>
          <div className="mt-4 max-w-xl overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface-muted)]">
            {thumbnailSrc ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={thumbnailSrc} alt={result.title} className="w-full object-cover" />
            ) : (
              <div className="flex aspect-video items-center justify-center gap-2 text-sm text-[var(--fg-muted)]">
                <ImageIcon className="h-6 w-6" />
                <span>No thumbnail preview available</span>
              </div>
            )}
          </div>
          {result.thumbnail?.width && result.thumbnail?.height ? (
            <p className="mt-2 text-xs text-[var(--fg-muted)]">
              Resolution: {result.thumbnail.width}×{result.thumbnail.height}
            </p>
          ) : null}
          {thumbnailDownloadSrc ? (
            <a
              href={thumbnailDownloadSrc}
              download
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-[var(--accent)] px-5 py-2.5 text-sm font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)]"
            >
              <Download className="h-4 w-4" />
              Download Thumbnail
            </a>
          ) : null}
        </section>
      ) : null}

      {/* Full reusable results component for video, audio, image, carousel, and profile picture */}
      {result && config.mode !== "thumbnail" ? (
        <MediaResults media={result} onReset={handleClear} />
      ) : null}

      <FeatureUnavailableModal
        open={unavailableModal !== null}
        mode={unavailableModal?.mode ?? "disabled"}
        featureName={config.title}
        customMessage={unavailableModal?.message}
        onClose={() => setUnavailableModal(null)}
      />
    </div>
  );
}

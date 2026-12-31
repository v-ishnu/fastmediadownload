"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Download,
  FileAudio,
  FileVideo,
  Image as ImageIcon,
  Layers,
  Loader2,
  RotateCcw,
} from "@/components/icons/VuesaxIcon";

import { ApiError, fetchJobStatus, resolveApiUrl, startMediaDownload } from "@/lib/api";
import { formatBytes, formatDuration } from "@/lib/format";
import { getContentTypeLabel } from "@/lib/platform";
import type { CarouselItem, ConversionType, InspectResponse, JobStatusResponse } from "@/types/media";
import { ImageMediaResults } from "./ImageMediaResults";
import { PlatformBadge } from "./PlatformBadge";

interface MediaResultsProps {
  media: InspectResponse;
  onReset: () => void;
}

const CONVERSION_LABELS: Record<ConversionType, string> = {
  mp4: "MP4 Video",
  mp3: "MP3 Audio",
  original: "Original",
  zip: "ZIP Archive",
};

export function MediaResults({ media, onReset }: MediaResultsProps) {
  if (media.is_image_only && media.images && media.images.length > 0) {
    return <ImageMediaResults media={media} onReset={onReset} />;
  }
  const carouselItems = useMemo<CarouselItem[]>(
    () => (media.is_carousel && media.media_items && media.media_items.length > 1 ? media.media_items : []),
    [media.is_carousel, media.media_items]
  );
  const [selectedItemIndex, setSelectedItemIndex] = useState<number>(0);
  const activeItem = carouselItems.length > 0 ? (carouselItems[selectedItemIndex] ?? carouselItems[0]) : null;

  const activeFormats = activeItem ? activeItem.formats : media.formats;
  const activeResolutions = activeItem ? activeItem.resolutions : media.resolutions;
  const activeAudioOptions = activeItem ? activeItem.audio_options : media.audio_options;
  const activeConversions = activeItem ? activeItem.available_conversions : media.available_conversions;

  const availableTabs = useMemo<ConversionType[]>(() => {
    if (activeConversions.length > 0) {
      return activeConversions;
    }
    return ["original"];
  }, [activeConversions]);

  const [activeTab, setActiveTab] = useState<ConversionType>(availableTabs[0]);
  const [selectedFormatId, setSelectedFormatId] = useState<string | null>(null);
  const [job, setJob] = useState<JobStatusResponse | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pollTimerRef = useRef<number | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  // Reset carousel selection when a new media item is inspected
  useEffect(() => {
    setSelectedItemIndex(0);
  }, [media]);

  // Sync tab + default real format whenever a new media item or carousel item is selected
  useEffect(() => {
    const initialTab = availableTabs[0];
    setActiveTab(initialTab);
    setJob(null);
    setError(null);
    setSubmitting(false);

    if (initialTab === "mp4") {
      setSelectedFormatId(activeResolutions[0]?.best_format_id ?? activeFormats.find((f) => f.media_kind === "video")?.format_id ?? null);
    } else if (initialTab === "mp3") {
      setSelectedFormatId(activeAudioOptions.find((a) => a.conversion === "mp3")?.format_id ?? activeAudioOptions[0]?.format_id ?? null);
    } else {
      setSelectedFormatId(activeFormats[0]?.format_id ?? null);
    }
  }, [media, selectedItemIndex, availableTabs, activeResolutions, activeFormats, activeAudioOptions]);

  // Select a sensible default format when user switches tabs
  const handleTabChange = (tab: ConversionType) => {
    setActiveTab(tab);
    setError(null);
    setJob(null);
    if (tab === "mp4") {
      setSelectedFormatId(
        activeResolutions[0]?.best_format_id ??
          activeFormats.find((f) => f.media_kind === "video")?.format_id ??
          null
      );
    } else if (tab === "mp3") {
      setSelectedFormatId(
        activeAudioOptions.find((a) => a.conversion === "mp3")?.format_id ??
          activeAudioOptions[0]?.format_id ??
          null
      );
    } else {
      setSelectedFormatId(activeFormats[0]?.format_id ?? null);
    }
  };

  // Cleanup polling on unmount
  useEffect(() => {
    return () => {
      if (pollTimerRef.current !== null) {
        window.clearTimeout(pollTimerRef.current);
      }
      abortRef.current?.abort();
    };
  }, []);

  const stopPolling = () => {
    if (pollTimerRef.current !== null) {
      window.clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    abortRef.current?.abort();
    abortRef.current = null;
  };

  const pollStatus = (jobId: string) => {
    stopPolling();
    const controller = new AbortController();
    abortRef.current = controller;

    const tick = async () => {
      try {
        const status = await fetchJobStatus(jobId, controller.signal);
        setJob(status);
        if (status.status === "ready" || status.status === "failed" || status.status === "expired") {
          stopPolling();
          if (status.status === "failed") {
            setError(status.error || "Processing failed. Please try another format.");
          }
          return;
        }
        pollTimerRef.current = window.setTimeout(tick, 1000);
      } catch (err) {
        if ((err as Error).name === "AbortError") return;
        stopPolling();
        setError(err instanceof ApiError ? err.message : "Lost connection while checking job status.");
      }
    };

    void tick();
  };

  const handleStartDownload = async () => {
    setError(null);
    setSubmitting(true);
    setJob(null);
    stopPolling();

    try {
      const created = await startMediaDownload({
        url: media.source_url,
        format_id: selectedFormatId,
        conversion: activeTab,
        item_index: activeItem ? activeItem.index : null,
      });
      setJob({
        job_id: created.job_id,
        status: created.status,
        platform: created.platform,
        conversion: created.conversion,
        progress: 2,
        message: created.message,
        title: media.title,
        filename: null,
        mime_type: null,
        file_size_bytes: null,
        download_token: null,
        download_url: null,
        expires_at: null,
        error: null,
        error_code: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      });
      pollStatus(created.job_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start download job.");
    } finally {
      setSubmitting(false);
    }
  };

  const isBusy =
    submitting ||
    (job !== null &&
      (job.status === "queued" ||
        job.status === "validating" ||
        job.status === "downloading" ||
        job.status === "processing"));

  const activeThumb = activeItem?.thumbnail ?? media.thumbnail;
  const thumbnailSrc = activeThumb?.url ? resolveApiUrl(activeThumb.url) : null;
  const thumbnailDownloadSrc = thumbnailSrc
    ? `${thumbnailSrc}${thumbnailSrc.includes("?") ? "&" : "?"}download=true`
    : null;
  const durationLabel = formatDuration(activeItem ? activeItem.duration_seconds : media.duration_seconds);

  const mp3Options = activeAudioOptions.filter((opt) => opt.conversion === "mp3");
  const originalOptions = activeFormats;

  return (
    <section
      aria-label="Inspection results"
      className="mx-auto mt-7 max-w-4xl overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)] text-left text-[var(--fg)] shadow-sm shadow-black/[0.03] dark:shadow-black/25"
    >
      <div className="grid gap-6 p-5 sm:grid-cols-[260px_1fr] sm:p-6">
        {/* Thumbnail & metadata column */}
        <div className="flex flex-col gap-3">
          <div className="relative aspect-video w-full overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface-muted)]">
            {thumbnailSrc ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={thumbnailSrc}
                alt={media.title}
                className="h-full w-full object-cover"
              />
            ) : (
              <div className="flex h-full w-full flex-col items-center justify-center gap-1.5 text-[var(--fg-muted)]">
                <ImageIcon className="h-7 w-7 opacity-60" />
                <span className="text-xs">No thumbnail preview</span>
              </div>
            )}
            {durationLabel ? (
              <span className="absolute right-2 bottom-2 inline-flex items-center gap-1 rounded-md bg-black/75 px-2 py-0.5 text-xs font-medium text-white backdrop-blur-sm">
                <Clock className="h-3 w-3" />
                {durationLabel}
              </span>
            ) : null}
          </div>

          {thumbnailDownloadSrc ? (
            <a
              href={thumbnailDownloadSrc}
              download
              className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] px-3 py-2 text-xs font-medium text-[var(--fg)] transition-colors hover:border-[var(--border-strong)] hover:bg-[var(--surface-2)]"
            >
              <ImageIcon className="h-3.5 w-3.5 text-[var(--fg-muted)]" />
              Download Thumbnail
            </a>
          ) : null}
        </div>

        {/* Details & format selection column */}
        <div className="flex min-w-0 flex-col">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <PlatformBadge
              platform={media.platform}
              suffix={getContentTypeLabel(media.content_type)}
              size="md"
            />
            <button
              type="button"
              onClick={() => {
                stopPolling();
                onReset();
              }}
              className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-[var(--fg-muted)] transition-colors hover:bg-[var(--surface-muted)] hover:text-[var(--fg)]"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              New URL
            </button>
          </div>

          <h2 className="mt-3 break-words text-lg font-semibold leading-snug text-[var(--fg)] sm:text-xl">
            {activeItem ? activeItem.title : media.title}
          </h2>
          {media.uploader ? (
            <p className="mt-1 truncate text-sm text-[var(--fg-muted)]">{media.uploader}</p>
          ) : null}

          {media.watermark_free === true ? (
            <p className="mt-2 inline-flex w-fit items-center rounded-full border border-[var(--success-border)] bg-[var(--success-bg)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--success-fg)]">
              Source reports non-watermarked stream
            </p>
          ) : null}

          {carouselItems.length > 0 ? (
            <div className="mt-4">
              <p className="mb-2 text-xs font-medium text-[var(--fg-muted)]">
                Carousel items ({carouselItems.length})
              </p>
              <div className="flex flex-wrap gap-1.5">
                {carouselItems.map((item) => {
                  const isCurrent = item.index === selectedItemIndex;
                  return (
                    <button
                      key={item.index}
                      type="button"
                      disabled={isBusy}
                      onClick={() => setSelectedItemIndex(item.index)}
                      className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors ${
                        isCurrent
                          ? "border-[var(--accent)] bg-[var(--accent)] text-[var(--accent-fg)]"
                          : "border-[var(--border)] bg-[var(--surface)] text-[var(--fg-muted)] hover:border-[var(--border-strong)] hover:text-[var(--fg)]"
                      } disabled:opacity-60`}
                    >
                      #{item.index + 1} · {getContentTypeLabel(item.content_type)}
                    </button>
                  );
                })}
              </div>
            </div>
          ) : null}

          {media.warnings.length > 0 ? (
            <div className="mt-3 rounded-lg border border-[var(--warning-border)] bg-[var(--warning-bg)] px-3 py-2 text-xs text-[var(--warning-fg)]">
              {media.warnings.map((warning) => (
                <p key={warning}>{warning}</p>
              ))}
            </div>
          ) : null}

          {/* Output type selector */}
          <div className="mt-5 flex flex-wrap gap-1 rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] p-1">
            {availableTabs.map((tab) => {
              const active = activeTab === tab;
              const Icon =
                tab === "mp4" ? FileVideo : tab === "mp3" ? FileAudio : Layers;
              return (
                <button
                  key={tab}
                  type="button"
                  onClick={() => handleTabChange(tab)}
                  disabled={isBusy}
                  className={`inline-flex flex-1 items-center justify-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-all sm:text-sm ${
                    active
                      ? "bg-[var(--surface)] text-[var(--fg)] shadow-xs"
                      : "text-[var(--fg-muted)] hover:text-[var(--fg)]"
                  } disabled:opacity-60`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{CONVERSION_LABELS[tab]}</span>
                </button>
              );
            })}
          </div>

          {/* Available real formats for selected tab */}
          <div className="mt-4 space-y-2">
            {activeTab === "mp4" ? (
              activeResolutions.length > 0 ? (
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {activeResolutions.map((res) => {
                    const selected = selectedFormatId === res.best_format_id;
                    const sizeText = formatBytes(res.filesize_bytes, res.filesize_approx);
                    return (
                      <button
                        key={res.best_format_id}
                        type="button"
                        disabled={isBusy}
                        onClick={() => {
                          setSelectedFormatId(res.best_format_id);
                          setJob(null);
                          setError(null);
                        }}
                        className={`flex items-center justify-between rounded-lg border px-3.5 py-2.5 text-left transition-all ${
                          selected
                            ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--fg)] ring-1 ring-[var(--accent)]/30"
                            : "border-[var(--border)] bg-[var(--surface)] text-[var(--fg)] hover:border-[var(--border-strong)] hover:bg-[var(--surface-muted)]"
                        } disabled:opacity-60`}
                      >
                        <div>
                          <div className="flex items-center gap-1.5 text-sm font-semibold">
                            <span>{res.resolution}</span>
                            {res.fps && res.fps > 30 ? (
                              <span className="text-xs font-normal text-[var(--fg-muted)]">
                                {Math.round(res.fps)}fps
                              </span>
                            ) : null}
                          </div>
                          <p className="text-[11px] text-[var(--fg-muted)]">
                            MP4{res.requires_merge ? " · merged audio" : ""}
                          </p>
                        </div>
                        <span className="text-xs font-medium text-[var(--fg-muted)]">
                          {sizeText ?? "Size varies"}
                        </span>
                      </button>
                    );
                  })}
                </div>
              ) : (
                <p className="rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] px-3.5 py-3 text-sm text-[var(--fg-muted)]">
                  Best available MP4 output from the source will be used.
                </p>
              )
            ) : activeTab === "mp3" ? (
              <div className="space-y-2">
                {(mp3Options.length > 0 ? mp3Options : activeAudioOptions).map((opt) => {
                  const selected = selectedFormatId === opt.format_id;
                  const sizeText = formatBytes(opt.filesize_bytes, opt.filesize_approx);
                  return (
                    <button
                      key={`${opt.format_id}-${opt.conversion}`}
                      type="button"
                      disabled={isBusy}
                      onClick={() => {
                        setSelectedFormatId(opt.format_id);
                        setJob(null);
                        setError(null);
                      }}
                      className={`flex w-full items-center justify-between rounded-lg border px-3.5 py-3 text-left transition-all ${
                        selected
                          ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--fg)] ring-1 ring-[var(--accent)]/30"
                          : "border-[var(--border)] bg-[var(--surface)] text-[var(--fg)] hover:border-[var(--border-strong)] hover:bg-[var(--surface-muted)]"
                      } disabled:opacity-60`}
                    >
                      <div>
                        <p className="text-sm font-semibold">MP3 Audio</p>
                        <p className="text-xs text-[var(--fg-muted)]">
                          {opt.label}
                        </p>
                      </div>
                      <span className="text-xs font-medium text-[var(--fg-muted)]">
                        {sizeText ?? "Converted"}
                      </span>
                    </button>
                  );
                })}
              </div>
            ) : (
              <div className="max-h-56 space-y-1.5 overflow-y-auto pr-1">
                {originalOptions.map((fmt) => {
                  const selected = selectedFormatId === fmt.format_id;
                  const sizeText = formatBytes(fmt.filesize_bytes, fmt.filesize_approx);
                  return (
                    <button
                      key={fmt.format_id}
                      type="button"
                      disabled={isBusy}
                      onClick={() => {
                        setSelectedFormatId(fmt.format_id);
                        setJob(null);
                        setError(null);
                      }}
                      className={`flex w-full items-center justify-between rounded-lg border px-3.5 py-2.5 text-left transition-all ${
                        selected
                          ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--fg)] ring-1 ring-[var(--accent)]/30"
                          : "border-[var(--border)] bg-[var(--surface)] text-[var(--fg)] hover:border-[var(--border-strong)] hover:bg-[var(--surface-muted)]"
                      } disabled:opacity-60`}
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium">{fmt.label}</p>
                        <p className="text-[11px] text-[var(--fg-muted)]">
                          ID {fmt.format_id}
                          {fmt.vcodec ? ` · ${fmt.vcodec}` : ""}
                          {fmt.acodec ? ` · ${fmt.acodec}` : ""}
                        </p>
                      </div>
                      <span className="ml-3 shrink-0 text-xs text-[var(--fg-muted)]">
                        {sizeText ?? "—"}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Processing / Error / Ready feedback */}
          {error ? (
            <div
              role="alert"
              className="mt-4 flex items-start gap-2 rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] px-3.5 py-2.5 text-sm text-[var(--danger-fg)]"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          ) : null}

          {job && isBusy ? (
            <div className="mt-4 rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] p-3.5">
              <div className="flex items-center justify-between text-xs font-medium text-[var(--fg)]">
                <span className="inline-flex items-center gap-2">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-[var(--accent)]" />
                  {job.message || "Processing media..."}
                </span>
                <span>{Math.round(job.progress)}%</span>
              </div>
              <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-[var(--border)]">
                <div
                  className="h-full rounded-full bg-[var(--accent)] transition-all duration-300"
                  style={{ width: `${Math.max(4, Math.min(100, job.progress))}%` }}
                />
              </div>
            </div>
          ) : null}

          {/* Primary action */}
          <div className="mt-5">
            {job?.status === "ready" && job.download_url ? (
              <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
                <a
                  href={resolveApiUrl(job.download_url)}
                  download={job.filename || undefined}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-lg bg-[#6d28d9] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#5b21b6] dark:bg-[#a78bfa] dark:text-[#140e24] dark:hover:bg-[#c4b5fd]"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  <span>
                    Save {job.filename ? job.filename.slice(0, 28) : "File"}
                    {job.file_size_bytes ? ` (${formatBytes(job.file_size_bytes)})` : ""}
                  </span>
                </a>
                <button
                  type="button"
                  onClick={handleStartDownload}
                  className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-4 py-2.5 text-sm font-medium text-[var(--fg)] transition-colors hover:bg-[var(--surface-muted)]"
                >
                  Reprocess
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={handleStartDownload}
                disabled={isBusy || activeFormats.length === 0}
                className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[var(--accent)] px-5 py-2.5 text-sm font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)] disabled:cursor-not-allowed disabled:opacity-55"
              >
                {isBusy ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Preparing {CONVERSION_LABELS[activeTab]}...</span>
                  </>
                ) : (
                  <>
                    <Download className="h-4 w-4" />
                    <span>Download {CONVERSION_LABELS[activeTab]}</span>
                  </>
                )}
              </button>
            )}
            <p className="mt-2 text-center text-[11px] text-[var(--fg-muted)]">
              Temporary files are served via one-off secure tokens and deleted automatically after expiry.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}

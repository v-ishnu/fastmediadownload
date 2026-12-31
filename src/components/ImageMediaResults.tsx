"use client";

import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  FolderArchive,
  Image as ImageIcon,
  Loader2,
  RotateCcw,
  UserCircle2,
} from "@/components/icons/VuesaxIcon";

import { ApiError, fetchJobStatus, resolveApiUrl, startMediaDownload } from "@/lib/api";
import { formatBytes } from "@/lib/format";
import { getContentTypeLabel } from "@/lib/platform";
import type { ImageAsset, InspectResponse, JobStatusResponse } from "@/types/media";
import { PlatformBadge } from "./PlatformBadge";

interface ImageMediaResultsProps {
  media: InspectResponse;
  onReset: () => void;
}

export function ImageMediaResults({ media, onReset }: ImageMediaResultsProps) {
  const images = media.images ?? [];
  const isProfileView =
    media.content_type === "profile" ||
    media.content_type === "profile_picture" ||
    media.content_type === "cover_photo";

  const [activeKey, setActiveKey] = useState<string | null>(null);
  const [job, setJob] = useState<JobStatusResponse | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pollTimerRef = useRef<number | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    setActiveKey(null);
    setJob(null);
    setError(null);
    setSubmitting(false);
  }, [media]);

  useEffect(() => {
    return () => {
      if (pollTimerRef.current !== null) window.clearTimeout(pollTimerRef.current);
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
            setError(status.error || "Download failed. Please try again.");
          }
          return;
        }
        pollTimerRef.current = window.setTimeout(tick, 900);
      } catch (err) {
        if ((err as Error).name === "AbortError") return;
        stopPolling();
        setError(err instanceof ApiError ? err.message : "Lost connection while checking job status.");
      }
    };

    void tick();
  };

  const triggerDownload = async (opts: {
    key: string;
    conversion: "original" | "zip";
    itemIndex?: number | null;
    imageRole?: "avatar" | "cover" | null;
  }) => {
    setError(null);
    setSubmitting(true);
    setActiveKey(opts.key);
    setJob(null);
    stopPolling();

    try {
      const created = await startMediaDownload({
        url: media.source_url,
        conversion: opts.conversion,
        item_index: opts.itemIndex ?? null,
        image_role: opts.imageRole ?? null,
      });
      setJob({
        job_id: created.job_id,
        status: created.status,
        platform: created.platform,
        conversion: created.conversion,
        progress: 5,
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
      setError(err instanceof ApiError ? err.message : "Could not start image download.");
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

  const renderAssetMeta = (asset: ImageAsset) => {
    const dims = asset.width && asset.height ? `${asset.width}×${asset.height}` : null;
    const size = formatBytes(asset.filesize_bytes);
    return (
      <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-[var(--fg-muted)]">
        <span className="rounded border border-[var(--border)] bg-[var(--surface-muted)] px-1.5 py-0.5 font-medium uppercase text-[var(--fg)]">
          {asset.ext}
        </span>
        {dims ? <span>{dims}</span> : null}
        {size ? <span>· {size}</span> : null}
      </div>
    );
  };

  return (
    <section
      aria-label="Image inspection results"
      className="mx-auto mt-7 max-w-4xl overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 text-left text-[var(--fg)] shadow-sm shadow-black/[0.03] sm:p-6 dark:shadow-black/25"
    >
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <PlatformBadge
            platform={media.platform}
            suffix={getContentTypeLabel(media.content_type)}
            size="md"
          />
          <span className="rounded-full border border-[var(--border)] bg-[var(--surface-muted)] px-2.5 py-0.5 text-xs font-medium text-[var(--fg-muted)]">
            {images.length} {images.length === 1 ? "image" : "images"}
          </span>
        </div>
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
        {media.title}
      </h2>
      {media.uploader ? (
        <p className="mt-1 text-sm text-[var(--fg-muted)]">@{media.uploader.replace(/^@/, "")}</p>
      ) : null}
      {media.caption ? (
        <p className="mt-2 line-clamp-3 text-sm leading-relaxed text-[var(--fg-muted)]">{media.caption}</p>
      ) : null}

      {media.warnings.length > 0 ? (
        <div className="mt-3 rounded-lg border border-[var(--warning-border)] bg-[var(--warning-bg)] px-3 py-2 text-xs text-[var(--warning-fg)]">
          {media.warnings.map((w) => (
            <p key={w}>{w}</p>
          ))}
        </div>
      ) : null}

      {/* Bulk ZIP action when multiple images exist */}
      {media.supports_zip && images.length > 1 ? (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--border)] bg-[var(--surface-muted)] px-4 py-3">
          <div className="flex items-center gap-2 text-sm text-[var(--fg)]">
            <FolderArchive className="h-4 w-4 text-[var(--accent)]" />
            <span>
              Download all <strong>{images.length}</strong> images as a single ZIP archive
            </span>
          </div>
          <button
            type="button"
            disabled={isBusy}
            onClick={() => triggerDownload({ key: "zip_all", conversion: "zip" })}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent)] px-3.5 py-2 text-xs font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)] disabled:opacity-60"
          >
            {isBusy && activeKey === "zip_all" ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <FolderArchive className="h-3.5 w-3.5" />
            )}
            Download All (ZIP)
          </button>
        </div>
      ) : null}

      {/* Profile media view */}
      {isProfileView ? (
        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          {images.map((asset) => {
            const previewSrc = asset.preview_url ? resolveApiUrl(asset.preview_url) : null;
            const role: "avatar" | "cover" | null = asset.is_profile_picture
              ? "avatar"
              : asset.is_cover_photo
              ? "cover"
              : null;
            const key = `profile_${asset.index}`;
            const label = asset.is_cover_photo ? "Cover Photo" : "Profile Picture";

            return (
              <div
                key={key}
                className="flex flex-col justify-between gap-4 rounded-xl border border-[var(--border)] bg-[var(--surface-muted)] p-4"
              >
                <div className="flex items-start gap-4">
                  <div
                    className={`relative shrink-0 overflow-hidden border border-[var(--border)] bg-[var(--surface)] ${
                      asset.is_cover_photo
                        ? "h-24 w-40 rounded-lg"
                        : "h-24 w-24 rounded-full"
                    }`}
                  >
                    {previewSrc ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={previewSrc} alt={label} className="h-full w-full object-cover" />
                    ) : (
                      <div className="flex h-full w-full items-center justify-center text-[var(--fg-muted)]">
                        {asset.is_cover_photo ? (
                          <ImageIcon className="h-7 w-7" />
                        ) : (
                          <UserCircle2 className="h-9 w-9" />
                        )}
                      </div>
                    )}
                  </div>
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <p className="text-sm font-semibold text-[var(--fg)]">{label}</p>
                    {renderAssetMeta(asset)}
                    {asset.resolution_note ? (
                      <p className="text-[11px] leading-snug text-[var(--fg-muted)]">
                        {asset.resolution_note}
                      </p>
                    ) : null}
                  </div>
                </div>

                <button
                  type="button"
                  disabled={isBusy}
                  onClick={() =>
                    triggerDownload({
                      key,
                      conversion: "original",
                      itemIndex: asset.index,
                      imageRole: role,
                    })
                  }
                  className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-[var(--accent)] px-3.5 py-2 text-xs font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)] disabled:opacity-60"
                >
                  {isBusy && activeKey === key ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Download className="h-3.5 w-3.5" />
                  )}
                  Download {label}
                </button>
              </div>
            );
          })}
        </div>
      ) : (
        /* Responsive single / carousel / album image grid */
        <div
          className={`mt-5 grid gap-4 ${
            images.length === 1
              ? "max-w-md grid-cols-1"
              : "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3"
          }`}
        >
          {images.map((asset) => {
            const previewSrc = asset.preview_url ? resolveApiUrl(asset.preview_url) : null;
            const key = `img_${asset.index}`;
            return (
              <div
                key={key}
                className="flex flex-col overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)]"
              >
                <div className="relative aspect-square w-full overflow-hidden bg-[var(--surface-muted)]">
                  {previewSrc ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={previewSrc}
                      alt={`${media.title} (${asset.index + 1})`}
                      className="h-full w-full object-contain"
                    />
                  ) : (
                    <div className="flex h-full w-full flex-col items-center justify-center gap-1 text-[var(--fg-muted)]">
                      <ImageIcon className="h-6 w-6 opacity-60" />
                      <span className="text-[11px]">Preview unavailable</span>
                    </div>
                  )}
                  {images.length > 1 ? (
                    <span className="absolute top-2 left-2 rounded-md bg-black/75 px-1.5 py-0.5 text-[11px] font-medium text-white">
                      #{asset.index + 1}
                    </span>
                  ) : null}
                </div>
                <div className="flex flex-1 flex-col justify-between gap-2.5 border-t border-[var(--border)] p-3">
                  {renderAssetMeta(asset)}
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() =>
                      triggerDownload({
                        key,
                        conversion: "original",
                        itemIndex: asset.index,
                      })
                    }
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-[var(--accent)] px-3 py-2 text-xs font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)] disabled:opacity-60"
                  >
                    {isBusy && activeKey === key ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <Download className="h-3.5 w-3.5" />
                    )}
                    Download Image
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Feedback / Ready download bar */}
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
              {job.message || "Preparing download..."}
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

      {job?.status === "ready" && job.download_url ? (
        <div className="mt-4 flex flex-col gap-2 sm:flex-row sm:items-center">
          <a
            href={resolveApiUrl(job.download_url)}
            download={job.filename || undefined}
            className="inline-flex flex-1 items-center justify-center gap-2 rounded-lg bg-[#6d28d9] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#5b21b6] dark:bg-[#a78bfa] dark:text-[#140e24] dark:hover:bg-[#c4b5fd]"
          >
            <CheckCircle2 className="h-4 w-4" />
            <span>
              Save {job.filename ? job.filename.slice(0, 36) : "File"}
              {job.file_size_bytes ? ` (${formatBytes(job.file_size_bytes)})` : ""}
            </span>
          </a>
        </div>
      ) : null}

      <p className="mt-4 text-center text-[11px] text-[var(--fg-muted)]">
        Original accessible image formats are preserved without re-encoding. Temporary files expire automatically.
      </p>
    </section>
  );
}

"use client";

import { ChangeEvent, FormEvent, useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  Loader2,
  LogOut,
  RefreshCw,
  Settings2,
  Shield,
  Trash2,
  X,
} from "@/components/icons/VuesaxIcon";

import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import { ApiError } from "@/lib/api";
import {
  deleteYouTubeCookies,
  fetchYouTubeCookieStatus,
  toggleYouTubeCookies,
  uploadYouTubeCookieFile,
  type YouTubeCookieStatus,
} from "@/lib/youtubeCookies";

const SESSION_KEY = "fmd_admin_token";

function formatTimestamp(iso: string | null): string {
  if (!iso) return "Never";
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

function formatBytes(bytes: number | null): string {
  if (bytes === null || bytes === undefined) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function YouTubeCookiesAdminPage() {
  const [token, setToken] = useState("");
  const [tokenInput, setTokenInput] = useState("");
  const [authed, setAuthed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [toggling, setToggling] = useState(false);
  const [removing, setRemoving] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const [status, setStatus] = useState<YouTubeCookieStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const loadStatus = async (tok: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchYouTubeCookieStatus(tok);
      setStatus(data);
      setToken(tok);
      setAuthed(true);
      try {
        window.sessionStorage.setItem(SESSION_KEY, tok);
      } catch {
        // ignore
      }
    } catch (err) {
      setAuthed(false);
      setStatus(null);
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Failed to load YouTube cookie status.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    try {
      const saved = window.sessionStorage.getItem(SESSION_KEY);
      if (saved) {
        setTokenInput(saved);
        void loadStatus(saved);
      }
    } catch {
      // ignore
    }
  }, []);

  const handleLogin = (e: FormEvent) => {
    e.preventDefault();
    const cleaned = tokenInput.trim();
    if (!cleaned) return;
    void loadStatus(cleaned);
  };

  const handleLogout = () => {
    setAuthed(false);
    setToken("");
    setStatus(null);
    setTokenInput("");
    setError(null);
    setNotice(null);
    try {
      window.sessionStorage.removeItem(SESSION_KEY);
    } catch {
      // ignore
    }
  };

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !token) return;

    setError(null);
    setNotice(null);

    if (!file.name.toLowerCase().endsWith(".txt")) {
      setError("Only .txt Netscape cookies.txt files are accepted.");
      e.target.value = "";
      return;
    }

    const maxBytes = status?.max_upload_bytes ?? 5242880;
    if (file.size === 0) {
      setError("Selected file is empty.");
      e.target.value = "";
      return;
    }
    if (file.size > maxBytes) {
      setError(`File exceeds the maximum allowed size (${formatBytes(maxBytes)}).`);
      e.target.value = "";
      return;
    }

    setUploading(true);
    setUploadProgress(0);
    try {
      const updated = await uploadYouTubeCookieFile(token, file, setUploadProgress);
      const wasReplacement = status?.file_status === "uploaded";
      setStatus(updated);
      setNotice(
        wasReplacement
          ? "YouTube cookies replaced and activated immediately. Active jobs continue uninterrupted."
          : "YouTube cookies uploaded, validated, and activated immediately."
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to upload cookie file.");
    } finally {
      setUploading(false);
      setUploadProgress(0);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleToggle = async () => {
    if (!status || !token) return;
    setError(null);
    setNotice(null);
    setToggling(true);
    try {
      const nextEnabled = !status.enabled;
      const updated = await toggleYouTubeCookies(token, nextEnabled);
      setStatus(updated);
      setNotice(
        nextEnabled
          ? "YouTube cookie authentication enabled immediately."
          : "YouTube cookie authentication disabled. YouTube will use anonymous extraction."
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update cookie setting.");
    } finally {
      setToggling(false);
    }
  };

  const handleDelete = async () => {
    if (!token) return;
    setError(null);
    setNotice(null);
    setRemoving(true);
    try {
      const updated = await deleteYouTubeCookies(token);
      setStatus(updated);
      setConfirmDelete(false);
      setNotice("YouTube cookie file removed and cookie authentication disabled.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to remove cookie file.");
    } finally {
      setRemoving(false);
    }
  };

  const fileBadgeClass =
    status?.file_status === "uploaded"
      ? "border-[var(--success-border)] bg-[var(--success-bg)] text-[var(--success-fg)]"
      : status?.file_status === "invalid"
      ? "border-[var(--danger-border)] bg-[var(--danger-bg)] text-[var(--danger-fg)]"
      : "border-[var(--border)] bg-[var(--surface-2)] text-[var(--fg-muted)]";

  return (
    <div className="min-h-screen flex flex-col bg-[var(--bg)] text-[var(--fg)]">
      <Header />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-10 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--surface-2)] text-[var(--fg)]">
              <Shield className="h-5 w-5" />
            </span>
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--fg-muted)]">
                Settings → Platform Configuration
              </p>
              <h1 className="text-xl font-bold tracking-tight text-[var(--fg)]">
                YouTube Cookies
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Link
              href="/admin/features"
              className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-medium text-[var(--fg)] hover:bg-[var(--surface-2)]"
            >
              <Settings2 className="h-3.5 w-3.5" />
              Features
            </Link>
            <Link
              href="/admin/pages"
              className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-medium text-[var(--fg)] hover:bg-[var(--surface-2)]"
            >
              <FileText className="h-3.5 w-3.5" />
              Pages
            </Link>
            {authed ? (
              <>
                <button
                  type="button"
                  onClick={() => void loadStatus(token)}
                  disabled={loading}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-medium text-[var(--fg)] hover:bg-[var(--surface-2)]"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
                  Refresh
                </button>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-medium text-[var(--fg-muted)] hover:bg-[var(--surface-2)] hover:text-[var(--fg)]"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  Sign out
                </button>
              </>
            ) : null}
          </div>
        </div>

        {error ? (
          <div
            role="alert"
            className="mt-5 flex items-center gap-2 rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] px-4 py-2.5 text-sm text-[var(--danger-fg)]"
          >
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        ) : null}

        {notice ? (
          <div className="mt-5 flex items-center gap-2 rounded-lg border border-[var(--success-border)] bg-[var(--success-bg)] px-4 py-2.5 text-sm text-[var(--success-fg)]">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{notice}</span>
          </div>
        ) : null}

        {!authed ? (
          <form
            onSubmit={handleLogin}
            className="mx-auto mt-12 max-w-md rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-xs"
          >
            <h2 className="text-base font-semibold text-[var(--fg)]">Admin Authentication</h2>
            <p className="mt-1 text-xs text-[var(--fg-muted)]">
              Enter your configured <code className="rounded bg-[var(--surface-2)] px-1 py-0.5">ADMIN_API_TOKEN</code> to manage YouTube cookies.
            </p>
            <input
              type="password"
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              placeholder="Admin API token"
              required
              autoComplete="off"
              className="mt-4 w-full rounded-xl border border-[var(--border)] bg-[var(--bg)] px-3.5 py-2.5 text-sm text-[var(--fg)] focus:border-[var(--border-strong)] focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading}
              className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--primary)] px-4 py-2.5 text-sm font-semibold text-[var(--primary-fg)] transition-opacity hover:opacity-90 disabled:opacity-60"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              Sign in
            </button>
          </form>
        ) : status ? (
          <div className="mt-8 space-y-6">
            {/* Status Overview */}
            <section className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span
                      aria-hidden="true"
                      className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-red-600/15 text-red-600 dark:text-red-400"
                    >
                      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor">
                        <path d="M21.58 7.19a2.5 2.5 0 0 0-1.76-1.77C18.25 5 12 5 12 5s-6.25 0-7.82.42A2.5 2.5 0 0 0 2.42 7.2 26.2 26.2 0 0 0 2 12a26.2 26.2 0 0 0 .42 4.81 2.5 2.5 0 0 0 1.76 1.77C5.75 19 12 19 12 19s6.25 0 7.82-.42a2.5 2.5 0 0 0 1.76-1.77A26.2 26.2 0 0 0 22 12a26.2 26.2 0 0 0-.42-4.81ZM10 15V9l5.2 3-5.2 3Z" />
                      </svg>
                    </span>
                    <h2 className="text-base font-semibold text-[var(--fg)]">
                      YouTube Cookie Authentication
                    </h2>
                    <span
                      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium capitalize ${fileBadgeClass}`}
                    >
                      File: {status.file_status}
                    </span>
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-[var(--fg-muted)]">
                    Applies exclusively to YouTube inspection and downloads. Stored securely outside public directories with restricted permissions. Cookie contents are never exposed in logs, databases, or API responses.
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => void handleToggle()}
                  disabled={toggling || (!status.enabled && status.file_status !== "uploaded")}
                  className={`inline-flex shrink-0 items-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-semibold transition-colors disabled:opacity-50 ${
                    status.enabled
                      ? "border-[var(--success-border)] bg-[var(--success-bg)] text-[var(--success-fg)]"
                      : "border-[var(--border)] bg-[var(--surface-2)] text-[var(--fg)]"
                  }`}
                >
                  {toggling ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                  {status.enabled ? "Enabled (Click to Disable)" : "Disabled (Click to Enable)"}
                </button>
              </div>

              <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-muted)]">
                    Active Mode
                  </p>
                  <p className="mt-1 text-sm font-semibold text-[var(--fg)]">
                    {status.configured_to_use_cookies ? "Using Cookies" : "Anonymous"}
                  </p>
                </div>
                <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-muted)]">
                    File Size
                  </p>
                  <p className="mt-1 text-sm font-semibold text-[var(--fg)]">
                    {formatBytes(status.file_size_bytes)}
                  </p>
                </div>
                <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-muted)]">
                    Last Upload
                  </p>
                  <p className="mt-1 text-xs font-medium text-[var(--fg)]">
                    {formatTimestamp(status.last_upload_at)}
                  </p>
                </div>
                <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-muted)]">
                    Last Replacement
                  </p>
                  <p className="mt-1 text-xs font-medium text-[var(--fg)]">
                    {formatTimestamp(status.last_replaced_at)}
                  </p>
                </div>
              </div>

              <div className="mt-4 grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-muted)]">
                    Last Validation
                  </p>
                  <p className="mt-1 text-xs font-medium text-[var(--fg)]">
                    {formatTimestamp(status.last_validated_at)}
                  </p>
                </div>
                <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-muted)]">
                    Last Error Category
                  </p>
                  <p className="mt-1 text-xs font-medium text-[var(--fg)]">
                    {status.last_error_category ?? "None"}
                  </p>
                </div>
              </div>
            </section>

            {/* Upload / Replace / Remove */}
            <section className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6">
              <h2 className="text-sm font-semibold text-[var(--fg)]">
                Upload or Replace Cookie File
              </h2>
              <p className="mt-1 text-xs text-[var(--fg-muted)]">
                Accepts Netscape-format <code className="rounded bg-[var(--surface-2)] px-1 py-0.5">cookies.txt</code> files up to {formatBytes(status.max_upload_bytes)}. Invalid uploads are rejected and leave the active file unchanged.
              </p>

              <input
                ref={fileInputRef}
                type="file"
                accept=".txt,text/plain"
                onChange={(e) => void handleFileChange(e)}
                className="sr-only"
                id="youtube-cookies-file"
                disabled={uploading}
              />

              <div className="mt-4 flex flex-wrap items-center gap-3">
                <label
                  htmlFor="youtube-cookies-file"
                  className={`inline-flex cursor-pointer items-center gap-2 rounded-xl bg-[var(--primary)] px-4 py-2.5 text-xs font-semibold text-[var(--primary-fg)] transition-opacity hover:opacity-90 ${
                    uploading ? "pointer-events-none opacity-60" : ""
                  }`}
                >
                  {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                  {status.file_status === "uploaded" ? "Replace cookies.txt" : "Upload cookies.txt"}
                </label>

                {status.file_status === "uploaded" ? (
                  <button
                    type="button"
                    onClick={() => setConfirmDelete(true)}
                    disabled={removing}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--danger-border)] bg-[var(--danger-bg)] px-4 py-2.5 text-xs font-semibold text-[var(--danger-fg)] transition-opacity hover:opacity-90 disabled:opacity-60"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Remove Cookies
                  </button>
                ) : null}
              </div>

              {uploading ? (
                <div className="mt-4 max-w-sm">
                  <div className="flex justify-between text-[11px] text-[var(--fg-muted)]">
                    <span>Uploading &amp; validating…</span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-[var(--surface-2)]">
                    <div
                      className="h-full rounded-full bg-[var(--accent)] transition-all"
                      style={{ width: `${uploadProgress}%` }}
                    />
                  </div>
                </div>
              ) : null}

              <p className="mt-4 text-[11px] leading-relaxed text-[var(--fg-muted)]">
                Note: Cookie authentication does not guarantee bypassing YouTube datacenter IP restrictions or bot verification.
              </p>
            </section>

            {/* Audit Log */}
            <section className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6">
              <h2 className="text-sm font-semibold text-[var(--fg)]">Recent Activity</h2>
              {status.audit_logs.length === 0 ? (
                <p className="mt-3 text-xs text-[var(--fg-muted)]">No cookie changes recorded yet.</p>
              ) : (
                <ul className="mt-3 divide-y divide-[var(--border)]">
                  {status.audit_logs.map((entry, idx) => (
                    <li key={`${entry.timestamp}-${idx}`} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-xs">
                      <div>
                        <span className="font-semibold uppercase tracking-wide text-[var(--fg)]">
                          {entry.action}
                        </span>
                        <span className="ml-2 text-[var(--fg-muted)]">{entry.detail}</span>
                      </div>
                      <span className="text-[11px] text-[var(--fg-muted)]">
                        {formatTimestamp(entry.timestamp)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        ) : null}

        {/* Confirmation Dialog before deleting cookies */}
        {confirmDelete ? (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Confirm removing YouTube cookies"
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
            onClick={() => !removing && setConfirmDelete(false)}
          >
            <div
              className="w-full max-w-md rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-xl"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-start justify-between gap-3">
                <h3 className="text-base font-semibold text-[var(--fg)]">
                  Remove YouTube Cookies?
                </h3>
                <button
                  type="button"
                  onClick={() => setConfirmDelete(false)}
                  aria-label="Close confirmation dialog"
                  className="rounded-lg p-1 text-[var(--fg-muted)] hover:bg-[var(--surface-2)] hover:text-[var(--fg)]"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              <p className="mt-2 text-sm text-[var(--fg-muted)]">
                This will overwrite and delete the active cookie file and immediately switch YouTube extraction back to anonymous mode.
              </p>
              <div className="mt-5 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setConfirmDelete(false)}
                  disabled={removing}
                  className="rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-2 text-xs font-medium text-[var(--fg)] hover:bg-[var(--surface-2)]"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={() => void handleDelete()}
                  disabled={removing}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-red-600 px-4 py-2 text-xs font-semibold text-white hover:bg-red-700 disabled:opacity-60"
                >
                  {removing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                  Remove Cookies
                </button>
              </div>
            </div>
          </div>
        ) : null}
      </main>
      <Footer />
    </div>
  );
}

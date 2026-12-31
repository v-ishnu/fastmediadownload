"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  FileText,
  Loader2,
  LogOut,
  PencilLine,
  RefreshCw,
  Save,
  Send,
  Settings2,
} from "@/components/icons/VuesaxIcon";

import { ApiError } from "@/lib/api";
import {
  fetchAdminPages,
  updateAdminPage,
  type AdminPageRecord,
  type PageAuditLog,
} from "@/lib/pages";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import { RichTextEditor } from "@/components/RichTextEditor";

const SESSION_KEY = "fmd_admin_token";

export default function AdminPagesPage() {
  const [token, setToken] = useState("");
  const [tokenInput, setTokenInput] = useState("");
  const [authed, setAuthed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [pages, setPages] = useState<AdminPageRecord[]>([]);
  const [auditLogs, setAuditLogs] = useState<PageAuditLog[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [content, setContent] = useState("");
  const [seoTitle, setSeoTitle] = useState("");
  const [seoDescription, setSeoDescription] = useState("");
  const [canonicalUrl, setCanonicalUrl] = useState("");
  const [saving, setSaving] = useState(false);
  const [confirmPublish, setConfirmPublish] = useState(false);

  const loadData = async (tok: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAdminPages(tok);
      setPages(data.pages);
      setAuditLogs(data.audit_logs);
      setToken(tok);
      setAuthed(true);
      try {
        window.sessionStorage.setItem(SESSION_KEY, tok);
      } catch {
        // ignore
      }
    } catch (err) {
      setAuthed(false);
      setError(err instanceof ApiError ? err.message : "Could not load admin pages.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    try {
      const saved = window.sessionStorage.getItem(SESSION_KEY);
      if (saved) void loadData(saved);
    } catch {
      // ignore
    }
  }, []);

  const openEditor = (page: AdminPageRecord) => {
    setSelectedSlug(page.slug);
    setTitle(page.draft_title ?? page.title);
    setDescription(page.draft_description ?? page.description);
    setContent(page.draft_content ?? page.content);
    setSeoTitle(page.draft_seo_title ?? page.seo_title);
    setSeoDescription(page.draft_seo_description ?? page.seo_description);
    setCanonicalUrl(page.draft_canonical_url ?? page.canonical_url ?? `/${page.slug}`);
    setError(null);
    setNotice(null);
  };

  const handleSave = async (mode: "draft" | "publish") => {
    if (!selectedSlug) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await updateAdminPage(token, selectedSlug, {
        title: title.trim(),
        description: description.trim(),
        content,
        seo_title: seoTitle.trim(),
        seo_description: seoDescription.trim(),
        canonical_url: canonicalUrl.trim() || null,
        mode,
      });
      setPages((prev) => prev.map((p) => (p.slug === updated.slug ? updated : p)));
      setNotice(
        mode === "draft"
          ? `Saved draft for "/${updated.slug}". Draft changes are private until published.`
          : `Published "/${updated.slug}". Changes are now live.`
      );
      setConfirmPublish(false);
      const refreshed = await fetchAdminPages(token);
      setAuditLogs(refreshed.audit_logs);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save page.");
    } finally {
      setSaving(false);
    }
  };

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault();
    const cleaned = tokenInput.trim();
    if (!cleaned) {
      setError("Enter your administrator API token.");
      return;
    }
    await loadData(cleaned);
  };

  const handleLogout = () => {
    setToken("");
    setTokenInput("");
    setAuthed(false);
    setPages([]);
    setAuditLogs([]);
    setSelectedSlug(null);
    setNotice(null);
    setError(null);
    try {
      window.sessionStorage.removeItem(SESSION_KEY);
    } catch {
      // ignore
    }
  };

  const activePage = pages.find((p) => p.slug === selectedSlug) ?? null;

  return (
    <div className="flex min-h-screen flex-col bg-[var(--bg)] text-[var(--fg)]">
      <Header />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-10 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--accent)] text-[var(--accent-fg)]">
              <FileText className="h-5 w-5" />
            </span>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-[var(--fg)]">Page Management</h1>
              <p className="text-sm text-[var(--fg-muted)]">
                Edit, preview, save drafts, and publish informational and legal pages.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/admin/features"
              className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-medium text-[var(--fg)] hover:bg-[var(--surface-muted)]"
            >
              <Settings2 className="h-3.5 w-3.5" />
              Features
            </Link>
            {authed ? (
              <>
                <button
                  type="button"
                  onClick={() => void loadData(token)}
                  disabled={loading}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-medium text-[var(--fg)] hover:bg-[var(--surface-muted)]"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
                  Refresh
                </button>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-medium text-[var(--fg-muted)] hover:bg-[var(--surface-muted)] hover:text-[var(--fg)]"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  Sign out
                </button>
              </>
            ) : null}
          </div>
        </div>

        {error ? (
          <div role="alert" className="mt-5 flex items-center gap-2 rounded-lg border border-[var(--danger-border)] bg-[var(--danger-bg)] px-4 py-2.5 text-sm text-[var(--danger-fg)]">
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
            className="mx-auto mt-10 max-w-md rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-xs"
          >
            <h2 className="text-base font-semibold text-[var(--fg)]">Administrator Sign-In</h2>
            <p className="mt-1 text-xs text-[var(--fg-muted)]">
              Verified directly by the backend using <code>ADMIN_API_TOKEN</code>.
            </p>
            <label htmlFor="admin-token" className="mt-4 block text-xs font-medium text-[var(--fg)]">
              Admin Bearer Token
            </label>
            <input
              id="admin-token"
              type="password"
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              placeholder="Enter ADMIN_API_TOKEN"
              className="mt-1.5 w-full rounded-xl border border-[var(--border)] bg-[var(--bg)] px-3.5 py-2.5 text-sm text-[var(--fg)] focus:border-[var(--border-strong)] focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading}
              className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--accent)] px-4 py-2.5 text-sm font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)] disabled:opacity-60"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              Access Page Editor
            </button>
          </form>
        ) : activePage ? (
          <section className="mt-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-3">
              <div>
                <p className="text-xs font-medium uppercase tracking-wide text-[var(--lime-ink)]">
                  Editing /{activePage.slug}
                </p>
                <p className="text-xs text-[var(--fg-muted)]">
                  Last updated {new Date(activePage.updated_at).toLocaleString()} by {activePage.updated_by}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedSlug(null)}
                  className="rounded-lg border border-[var(--border)] px-3 py-1.5 text-xs font-medium text-[var(--fg-muted)] hover:bg-[var(--surface-muted)] hover:text-[var(--fg)]"
                >
                  Back to list
                </button>
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => void handleSave("draft")}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] px-3.5 py-1.5 text-xs font-semibold text-[var(--fg)] hover:border-[var(--border-strong)] disabled:opacity-60"
                >
                  {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
                  Save Draft
                </button>
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => setConfirmPublish(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent)] px-3.5 py-1.5 text-xs font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] disabled:opacity-60"
                >
                  <Send className="h-3.5 w-3.5" />
                  Publish
                </button>
              </div>
            </div>

            <div className="grid gap-4 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium text-[var(--fg)]">Page Title</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-sm text-[var(--fg)] focus:border-[var(--border-strong)] focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-[var(--fg)]">URL Slug (locked for route safety)</label>
                <input
                  type="text"
                  value={`/${activePage.slug}`}
                  disabled
                  className="mt-1 w-full rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] px-3 py-2 text-sm text-[var(--fg-muted)]"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-xs font-medium text-[var(--fg)]">Page Subtitle / Intro</label>
                <input
                  type="text"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-sm text-[var(--fg)] focus:border-[var(--border-strong)] focus:outline-none"
                />
              </div>
            </div>

            <RichTextEditor value={content} onChange={setContent} />

            {/* SEO metadata fields */}
            <div className="grid gap-4 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium text-[var(--fg)]">SEO Title</label>
                <input
                  type="text"
                  value={seoTitle}
                  onChange={(e) => setSeoTitle(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-sm text-[var(--fg)] focus:border-[var(--border-strong)] focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-[var(--fg)]">Canonical URL</label>
                <input
                  type="text"
                  value={canonicalUrl}
                  onChange={(e) => setCanonicalUrl(e.target.value)}
                  placeholder={`/${activePage.slug}`}
                  className="mt-1 w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-sm text-[var(--fg)] focus:border-[var(--border-strong)] focus:outline-none"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-xs font-medium text-[var(--fg)]">SEO Meta Description</label>
                <textarea
                  rows={2}
                  value={seoDescription}
                  onChange={(e) => setSeoDescription(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-sm text-[var(--fg)] focus:border-[var(--border-strong)] focus:outline-none"
                />
              </div>
            </div>
          </section>
        ) : (
          <>
            <div className="mt-6 overflow-x-auto rounded-xl border border-[var(--border)] bg-[var(--surface)]">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[var(--border)] bg-[var(--surface-muted)] text-[var(--fg-muted)]">
                  <tr>
                    <th className="px-4 py-3 font-medium">Page</th>
                    <th className="px-4 py-3 font-medium">Slug</th>
                    <th className="px-4 py-3 font-medium">Status</th>
                    <th className="px-4 py-3 font-medium">Last Updated</th>
                    <th className="px-4 py-3 font-medium">Updated By</th>
                    <th className="px-4 py-3 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {pages.map((p) => (
                    <tr key={p.slug} className="transition-colors hover:bg-[var(--surface-muted)]/60">
                      <td className="px-4 py-3 font-semibold text-[var(--fg)]">{p.title}</td>
                      <td className="px-4 py-3 font-mono text-[var(--fg-muted)]">/{p.slug}</td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="rounded border border-[var(--success-border)] bg-[var(--success-bg)] px-1.5 py-0.5 text-[11px] font-semibold capitalize text-[var(--success-fg)]">
                            {p.status}
                          </span>
                          {p.has_draft ? (
                            <span className="rounded border border-[var(--warning-border)] bg-[var(--warning-bg)] px-1.5 py-0.5 text-[11px] font-semibold text-[var(--warning-fg)]">
                              Unpublished Draft
                            </span>
                          ) : null}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-[var(--fg-muted)]">
                        {new Date(p.updated_at).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-[var(--fg-muted)]">{p.updated_by}</td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <Link
                            href={`/${p.slug}`}
                            target="_blank"
                            className="inline-flex items-center gap-1 rounded-lg border border-[var(--border)] px-2.5 py-1.5 text-xs font-medium text-[var(--fg-muted)] hover:bg-[var(--surface-muted)] hover:text-[var(--fg)]"
                          >
                            <ExternalLink className="h-3 w-3" />
                            View
                          </Link>
                          <button
                            type="button"
                            onClick={() => openEditor(p)}
                            className="inline-flex items-center gap-1 rounded-lg bg-[var(--accent)] px-2.5 py-1.5 text-xs font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)]"
                          >
                            <PencilLine className="h-3 w-3" />
                            Edit
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <section className="mt-10">
              <h2 className="text-base font-semibold text-[var(--fg)]">Recent Page Audit Log</h2>
              <div className="mt-3 overflow-x-auto rounded-xl border border-[var(--border)] bg-[var(--surface)]">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[var(--border)] bg-[var(--surface-muted)] text-[var(--fg-muted)]">
                    <tr>
                      <th className="px-4 py-2.5 font-medium">Slug</th>
                      <th className="px-4 py-2.5 font-medium">Action</th>
                      <th className="px-4 py-2.5 font-medium">Actor</th>
                      <th className="px-4 py-2.5 font-medium">Time</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {auditLogs.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="px-4 py-4 text-center text-[var(--fg-muted)]">
                          No page edits recorded yet.
                        </td>
                      </tr>
                    ) : (
                      auditLogs.map((log) => (
                        <tr key={log.id}>
                          <td className="px-4 py-2.5 font-mono text-[var(--fg)]">/{log.slug}</td>
                          <td className="px-4 py-2.5 text-[var(--fg)]">{log.action}</td>
                          <td className="px-4 py-2.5 text-[var(--fg-muted)]">{log.actor}</td>
                          <td className="px-4 py-2.5 text-[var(--fg-muted)]">
                            {new Date(log.created_at).toLocaleString()}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </main>

      {confirmPublish && activePage ? (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
          onClick={() => setConfirmPublish(false)}
        >
          <div
            className="w-full max-w-md rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <h2 className="text-base font-semibold text-[var(--fg)]">Publish Page Changes?</h2>
            <p className="mt-2 text-sm text-[var(--fg-muted)]">
              Updates to <strong className="text-[var(--fg)]">/{activePage.slug}</strong> will go live immediately for all public visitors.
            </p>
            <div className="mt-6 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmPublish(false)}
                className="rounded-xl border border-[var(--border)] px-4 py-2 text-xs font-medium text-[var(--fg-muted)] hover:bg-[var(--surface-muted)]"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleSave("publish")}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--accent)] px-4 py-2 text-xs font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] disabled:opacity-60"
              >
                {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                Confirm Publish
              </button>
            </div>
          </div>
        </div>
      ) : null}

      <Footer />
    </div>
  );
}

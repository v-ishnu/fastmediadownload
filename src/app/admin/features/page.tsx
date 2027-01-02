"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { AlertCircle, CheckCircle2, FileText, Loader2, LogOut, RefreshCw, Search, Shield } from "@/components/icons/VuesaxIcon";

import { ApiError } from "@/lib/api";
import {
  fetchAdminFeatures,
  updateAdminFeature,
  type FeatureAuditLog,
  type FeatureRecord,
  type FeatureStatus,
} from "@/lib/features";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";

const SESSION_KEY = "fmd_admin_token";

const STATUS_BADGE: Record<FeatureStatus, string> = {
  enabled: "border-[var(--success-border)] bg-[var(--success-bg)] text-[var(--success-fg)]",
  disabled: "border-[var(--danger-border)] bg-[var(--danger-bg)] text-[var(--danger-fg)]",
  maintenance: "border-[var(--warning-border)] bg-[var(--warning-bg)] text-[var(--warning-fg)]",
};

export default function AdminFeaturesPage() {
  const [token, setToken] = useState("");
  const [tokenInput, setTokenInput] = useState("");
  const [authed, setAuthed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [features, setFeatures] = useState<FeatureRecord[]>([]);
  const [auditLogs, setAuditLogs] = useState<FeatureAuditLog[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [query, setQuery] = useState("");
  const [platformFilter, setPlatformFilter] = useState("all");
  const [pending, setPending] = useState<{
    feature: FeatureRecord;
    status: FeatureStatus;
    maintenance_message: string;
  } | null>(null);
  const [saving, setSaving] = useState(false);

  const loadData = async (tok: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAdminFeatures(tok);
      setFeatures(data.features);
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
      setError(err instanceof ApiError ? err.message : "Could not load admin features.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    try {
      const saved = window.sessionStorage.getItem(SESSION_KEY);
      if (saved) {
        void loadData(saved);
      }
    } catch {
      // ignore
    }
  }, []);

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
    setFeatures([]);
    setAuditLogs([]);
    setNotice(null);
    setError(null);
    try {
      window.sessionStorage.removeItem(SESSION_KEY);
    } catch {
      // ignore
    }
  };

  const handleConfirmSave = async () => {
    if (!pending) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await updateAdminFeature(token, pending.feature.key, {
        status: pending.status,
        maintenance_message: pending.status === "maintenance" ? pending.maintenance_message : null,
      });
      setFeatures((prev) => prev.map((f) => (f.key === updated.key ? updated : f)));
      setNotice(`Updated "${updated.name}" to ${updated.status}.`);
      setPending(null);
      const refreshed = await fetchAdminFeatures(token);
      setAuditLogs(refreshed.audit_logs);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update feature.");
    } finally {
      setSaving(false);
    }
  };

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return features.filter((f) => {
      if (platformFilter !== "all" && f.platform !== platformFilter) return false;
      if (!q) return true;
      return (
        f.name.toLowerCase().includes(q) ||
        f.key.toLowerCase().includes(q) ||
        f.description.toLowerCase().includes(q)
      );
    });
  }, [features, query, platformFilter]);

  const counts = useMemo(
    () => ({
      total: features.length,
      enabled: features.filter((f) => f.status === "enabled").length,
      disabled: features.filter((f) => f.status === "disabled").length,
      maintenance: features.filter((f) => f.status === "maintenance").length,
    }),
    [features]
  );

  return (
    <div className="flex min-h-screen flex-col bg-[var(--bg)] text-[var(--fg)]">
      <Header />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-10 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--accent)] text-[var(--accent-fg)]">
              <Shield className="h-5 w-5" />
            </span>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-[var(--fg)]">
                Feature Management
              </h1>
              <p className="text-sm text-[var(--fg-muted)]">
                Enable, disable, or place features into maintenance without redeploying.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Link
              href="/admin/settings/youtube-cookies"
              className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-xs font-medium text-[var(--fg)] hover:bg-[var(--surface-2)]"
            >
              <Shield className="h-3.5 w-3.5" />
              YouTube Cookies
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
                  onClick={() => void loadData(token)}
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
              className="mt-1.5 w-full rounded-xl border border-[var(--border)] bg-[var(--bg)] px-3.5 py-2.5 text-sm text-[var(--fg)] focus:border-[var(--accent)] focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading}
              className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--accent)] px-4 py-2.5 text-sm font-semibold text-[var(--accent-fg)] transition-colors hover:bg-[var(--accent-hover)] disabled:opacity-60"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              Access Admin Panel
            </button>
          </form>
        ) : (
          <>
            {/* Overview stats */}
            <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
              {[
                { label: "Total Features", value: counts.total },
                { label: "Enabled", value: counts.enabled },
                { label: "Disabled", value: counts.disabled },
                { label: "Maintenance", value: counts.maintenance },
              ].map((s) => (
                <div key={s.label} className="rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-3.5">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-muted)]">{s.label}</p>
                  <p className="mt-1 text-2xl font-semibold tabular-nums text-[var(--fg)]">{s.value}</p>
                </div>
              ))}
            </div>

            {/* Search & filter */}
            <div className="mt-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="relative w-full max-w-sm">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--fg-muted)]" />
                <input
                  type="search"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search features..."
                  className="w-full rounded-lg border border-[var(--border)] bg-[var(--surface)] py-2 pl-9 pr-3 text-sm text-[var(--fg)] placeholder:text-[var(--fg-muted)]/75 focus:border-[var(--accent)] focus:outline-none"
                />
              </div>
              <div className="flex flex-wrap gap-1.5">
                {["all", "youtube", "facebook", "instagram", "tiktok", "twitter", "reddit", "pinterest"].map((plat) => (
                  <button
                    key={plat}
                    type="button"
                    onClick={() => setPlatformFilter(plat)}
                    className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium capitalize transition-colors ${
                      platformFilter === plat
                        ? "border-[var(--accent)] bg-[var(--accent)] text-[var(--accent-fg)]"
                        : "border-[var(--border)] bg-[var(--surface)] text-[var(--fg-muted)] hover:border-[var(--border-strong)] hover:text-[var(--fg)]"
                    }`}
                  >
                    {plat}
                  </button>
                ))}
              </div>
            </div>

            {/* Feature list */}
            <div className="mt-4 divide-y divide-[var(--border)] overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)]">
              {filtered.length === 0 ? (
                <div className="px-4 py-8 text-center text-sm text-[var(--fg-muted)]">
                  No features match your current filter.
                </div>
              ) : filtered.map((feat) => (
                <div
                  key={feat.key}
                  className="flex flex-col gap-3 px-4 py-3.5 transition-colors hover:bg-[var(--surface-muted)]/60 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-[var(--fg)]">{feat.name}</span>
                      <span className="rounded border border-[var(--border)] bg-[var(--surface-muted)] px-1.5 py-0.5 text-[11px] font-medium capitalize text-[var(--fg-muted)]">
                        {feat.platform}
                      </span>
                      <span className={`rounded border px-1.5 py-0.5 text-[11px] font-semibold capitalize ${STATUS_BADGE[feat.status]}`}>
                        {feat.status}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-[var(--fg-muted)]">{feat.description}</p>
                    {feat.maintenance_message ? (
                      <p className="mt-1 text-xs italic text-[var(--warning-fg)]">
                        Note: {feat.maintenance_message}
                      </p>
                    ) : null}
                    <p className="mt-1 text-[11px] text-[var(--fg-muted)]/85">
                      Key: <code>{feat.key}</code> · Updated: {new Date(feat.updated_at).toLocaleString()}
                    </p>
                  </div>

                  <div className="flex shrink-0 flex-wrap gap-1.5">
                    {(["enabled", "disabled", "maintenance"] as FeatureStatus[]).map((st) => (
                      <button
                        key={st}
                        type="button"
                        disabled={feat.status === st}
                        onClick={() =>
                          setPending({
                            feature: feat,
                            status: st,
                            maintenance_message: feat.maintenance_message || "",
                          })
                        }
                        className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium capitalize transition-colors ${
                          feat.status === st
                            ? "cursor-default border-[var(--border)] bg-[var(--surface-muted)] text-[var(--fg-muted)] opacity-60"
                            : "border-[var(--border)] bg-[var(--surface)] text-[var(--fg)] hover:border-[var(--accent)] hover:text-[var(--accent)]"
                        }`}
                      >
                        {st === "enabled" ? "Enable" : st === "disabled" ? "Disable" : "Maintenance"}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            {/* Audit log */}
            <section className="mt-10">
              <h2 className="text-base font-semibold text-[var(--fg)]">Recent Audit Log</h2>
              <div className="mt-3 overflow-x-auto rounded-2xl border border-[var(--border)] bg-[var(--surface)]">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[var(--border)] bg-[var(--surface-2)] text-[var(--fg-muted)]">
                    <tr>
                      <th className="px-4 py-2.5 font-medium">Feature</th>
                      <th className="px-4 py-2.5 font-medium">Change</th>
                      <th className="px-4 py-2.5 font-medium">Actor</th>
                      <th className="px-4 py-2.5 font-medium">Time</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {auditLogs.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="px-4 py-4 text-center text-[var(--fg-muted)]">
                          No feature changes recorded yet.
                        </td>
                      </tr>
                    ) : (
                      auditLogs.map((log) => (
                        <tr key={log.id}>
                          <td className="px-4 py-2.5 font-mono text-[var(--fg)]">{log.feature_key}</td>
                          <td className="px-4 py-2.5 text-[var(--fg-muted)]">
                            {log.old_status} → <strong className="text-[var(--fg)]">{log.new_status}</strong>
                          </td>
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

      {/* Confirmation dialog */}
      {pending ? (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
          onClick={() => setPending(null)}
        >
          <div
            className="w-full max-w-md rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <h2 className="text-base font-semibold text-[var(--fg)]">Confirm Feature Change</h2>
            <p className="mt-2 text-sm text-[var(--fg-muted)]">
              Change <strong className="text-[var(--fg)]">{pending.feature.name}</strong> from{" "}
              <strong>{pending.feature.status}</strong> to <strong className="capitalize">{pending.status}</strong>?
            </p>
            {pending.status === "maintenance" ? (
              <div className="mt-4">
                <label className="block text-xs font-medium text-[var(--fg)]">
                  Optional maintenance message
                </label>
                <input
                  type="text"
                  value={pending.maintenance_message}
                  onChange={(e) =>
                    setPending({ ...pending, maintenance_message: e.target.value })
                  }
                  placeholder="We're making improvements. Please try again later."
                  className="mt-1 w-full rounded-xl border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-sm text-[var(--fg)] focus:border-[var(--accent)] focus:outline-none"
                />
              </div>
            ) : null}
            <div className="mt-6 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setPending(null)}
                className="rounded-xl border border-[var(--border)] px-4 py-2 text-xs font-medium text-[var(--fg-muted)] hover:bg-[var(--surface-2)]"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleConfirmSave()}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--accent)] px-4 py-2 text-xs font-semibold text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] disabled:opacity-60"
              >
                {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                Confirm
              </button>
            </div>
          </div>
        </div>
      ) : null}

      <Footer />
    </div>
  );
}

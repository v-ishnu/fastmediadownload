import { ApiError, resolveApiUrl } from "./api";

export interface PublicPageRecord {
  slug: string;
  title: string;
  description: string;
  content: string;
  seo_title: string;
  seo_description: string;
  canonical_url: string | null;
  status: "published" | "draft";
  updated_at: string;
}

export interface AdminPageRecord extends PublicPageRecord {
  has_draft: boolean;
  draft_title: string | null;
  draft_description: string | null;
  draft_content: string | null;
  draft_seo_title: string | null;
  draft_seo_description: string | null;
  draft_canonical_url: string | null;
  created_at: string;
  updated_by: string;
}

export interface PageAuditLog {
  id: number;
  slug: string;
  action: string;
  actor: string;
  created_at: string;
}

export interface PageUpdatePayload {
  title: string;
  description: string;
  content: string;
  seo_title: string;
  seo_description: string;
  canonical_url?: string | null;
  mode: "draft" | "publish";
}

export async function fetchPublicPageServer(slug: string): Promise<PublicPageRecord | null> {
  try {
    const resp = await fetch(resolveApiUrl(`/api/pages/${encodeURIComponent(slug)}`), {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!resp.ok) return null;
    const data = (await resp.json()) as { page?: PublicPageRecord };
    return data.page ?? null;
  } catch {
    return null;
  }
}

export async function fetchPublicPagesServer(): Promise<PublicPageRecord[]> {
  try {
    const resp = await fetch(resolveApiUrl("/api/pages"), {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!resp.ok) return [];
    const data = (await resp.json()) as { pages?: PublicPageRecord[] };
    return Array.isArray(data.pages) ? data.pages : [];
  } catch {
    return [];
  }
}

export async function fetchAdminPages(token: string): Promise<{
  pages: AdminPageRecord[];
  audit_logs: PageAuditLog[];
}> {
  const resp = await fetch(resolveApiUrl("/api/admin/pages"), {
    method: "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
    cache: "no-store",
  });
  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    let code: string | undefined;
    try {
      const body = (await resp.json()) as { error?: string; code?: string };
      if (body.error) msg = body.error;
      code = body.code;
    } catch {
      // ignore
    }
    throw new ApiError(msg, resp.status, code);
  }
  return (await resp.json()) as { pages: AdminPageRecord[]; audit_logs: PageAuditLog[] };
}

export async function updateAdminPage(
  token: string,
  slug: string,
  payload: PageUpdatePayload
): Promise<AdminPageRecord> {
  const resp = await fetch(resolveApiUrl(`/api/admin/pages/${encodeURIComponent(slug)}`), {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    let code: string | undefined;
    try {
      const body = (await resp.json()) as { error?: string; code?: string };
      if (body.error) msg = body.error;
      code = body.code;
    } catch {
      // ignore
    }
    throw new ApiError(msg, resp.status, code);
  }
  const data = (await resp.json()) as { page: AdminPageRecord };
  return data.page;
}

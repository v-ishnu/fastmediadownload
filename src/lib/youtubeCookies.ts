import { ApiError, resolveApiUrl } from "./api";

export type YouTubeCookieFileStatus = "uploaded" | "missing" | "invalid";

export interface YouTubeCookieAuditLog {
  action: string;
  actor: string;
  timestamp: string;
  detail: string;
}

export interface YouTubeCookieStatus {
  enabled: boolean;
  file_status: YouTubeCookieFileStatus;
  configured_to_use_cookies: boolean;
  file_size_bytes: number | null;
  max_upload_bytes: number;
  last_upload_at: string | null;
  last_replaced_at: string | null;
  last_validated_at: string | null;
  last_error_category: string | null;
  audit_logs: YouTubeCookieAuditLog[];
}

async function parseError(resp: Response): Promise<ApiError> {
  let msg = `Request failed (${resp.status})`;
  let code: string | undefined;
  try {
    const body = (await resp.json()) as { error?: string; code?: string };
    if (body.error) msg = body.error;
    code = body.code;
  } catch {
    // ignore
  }
  return new ApiError(msg, resp.status, code);
}

export async function fetchYouTubeCookieStatus(token: string): Promise<YouTubeCookieStatus> {
  const resp = await fetch(resolveApiUrl("/api/admin/youtube/cookies/status"), {
    method: "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
    cache: "no-store",
  });
  if (!resp.ok) throw await parseError(resp);
  return (await resp.json()) as YouTubeCookieStatus;
}

export function uploadYouTubeCookieFile(
  token: string,
  file: File,
  onProgress?: (percent: number) => void
): Promise<YouTubeCookieStatus> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", resolveApiUrl("/api/admin/youtube/cookies/upload"), true);
    xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.setRequestHeader("Content-Type", "text/plain; charset=utf-8");
    xhr.setRequestHeader("X-Cookie-Filename", file.name);
    xhr.setRequestHeader("Accept", "application/json");

    xhr.upload.onprogress = (evt) => {
      if (evt.lengthComputable && onProgress) {
        onProgress(Math.round((evt.loaded / evt.total) * 100));
      }
    };

    xhr.onload = () => {
      let body: Record<string, unknown> = {};
      try {
        body = JSON.parse(xhr.responseText || "{}") as Record<string, unknown>;
      } catch {
        // ignore
      }
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(body as unknown as YouTubeCookieStatus);
      } else {
        const msg =
          typeof body.error === "string"
            ? body.error
            : `Upload failed (${xhr.status})`;
        const code = typeof body.code === "string" ? body.code : undefined;
        reject(new ApiError(msg, xhr.status, code));
      }
    };

    xhr.onerror = () => {
      reject(new ApiError("Network error while uploading cookie file.", 0));
    };

    xhr.send(file);
  });
}

export async function toggleYouTubeCookies(
  token: string,
  enabled: boolean
): Promise<YouTubeCookieStatus> {
  const resp = await fetch(resolveApiUrl("/api/admin/youtube/cookies"), {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ enabled }),
  });
  if (!resp.ok) throw await parseError(resp);
  return (await resp.json()) as YouTubeCookieStatus;
}

export async function deleteYouTubeCookies(token: string): Promise<YouTubeCookieStatus> {
  const resp = await fetch(resolveApiUrl("/api/admin/youtube/cookies"), {
    method: "DELETE",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
  });
  if (!resp.ok) throw await parseError(resp);
  return (await resp.json()) as YouTubeCookieStatus;
}

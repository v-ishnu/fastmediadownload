import type {
  ConversionType,
  DownloadCreatedResponse,
  InspectResponse,
  JobStatusResponse,
} from "@/types/media";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  code?: string;
  retryAfter?: number;

  constructor(message: string, status: number, code?: string, retryAfter?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.retryAfter = retryAfter;
  }
}

export function resolveApiUrl(path: string): string {
  if (path.startsWith("http://") || path.startsWith("https://")) {
    return path;
  }
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${API_BASE}${normalized}`;
}

async function parseErrorResponse(resp: Response): Promise<ApiError> {
  const retryHeader = resp.headers.get("retry-after");
  const retryAfter = retryHeader ? Number.parseInt(retryHeader, 10) : undefined;
  let message = `Request failed (${resp.status}).`;
  let code: string | undefined;

  try {
    const data = (await resp.json()) as { error?: string; code?: string; detail?: string };
    if (data.error) message = data.error;
    else if (data.detail) message = data.detail;
    code = data.code;
  } catch {
    // Non-JSON response fallback
  }
  return new ApiError(message, resp.status, code, Number.isFinite(retryAfter) ? retryAfter : undefined);
}

export async function inspectMedia(url: string, signal?: AbortSignal): Promise<InspectResponse> {
  const resp = await fetch(resolveApiUrl("/api/media/inspect"), {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ url }),
    signal,
  });

  if (!resp.ok) {
    throw await parseErrorResponse(resp);
  }
  return (await resp.json()) as InspectResponse;
}

export async function startMediaDownload(params: {
  url: string;
  format_id?: string | null;
  conversion: ConversionType;
  item_index?: number | null;
  image_role?: "avatar" | "cover" | null;
}): Promise<DownloadCreatedResponse> {
  const resp = await fetch(resolveApiUrl("/api/media/download"), {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(params),
  });

  if (!resp.ok) {
    throw await parseErrorResponse(resp);
  }
  return (await resp.json()) as DownloadCreatedResponse;
}

export async function fetchJobStatus(jobId: string, signal?: AbortSignal): Promise<JobStatusResponse> {
  const resp = await fetch(resolveApiUrl(`/api/media/status/${encodeURIComponent(jobId)}`), {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    signal,
  });

  if (!resp.ok) {
    throw await parseErrorResponse(resp);
  }
  return (await resp.json()) as JobStatusResponse;
}

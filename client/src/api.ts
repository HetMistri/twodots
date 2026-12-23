const API = "/api/v1";

export type FieldErrors = Record<string, string>;

export class ApiError extends Error {
  code: string;
  fields: FieldErrors;
  status: number;
  constructor(code: string, message: string, fields: FieldErrors, status: number) {
    super(message);
    this.code = code;
    this.fields = fields;
    this.status = status;
  }
}

function getCsrf(): string {
  const m = document.cookie.match(/csrftoken=([^;]+)/);
  if (!m) return "";
  try {
    return decodeURIComponent(m[1]);
  } catch {
    return m[1];
  }
}

export function firstFieldError(fields: FieldErrors, key: string): string | undefined {
  const v = fields[key];
  if (Array.isArray(v)) return v[0];
  return v;
}

export async function api<T = unknown>(path: string, opts: RequestInit = {}): Promise<T> {
  const method = (opts.method || "GET").toUpperCase();
  const headers: Record<string, string> = { "Content-Type": "application/json", ...((opts.headers as Record<string, string>) || {}) };
  if (method !== "GET" && method !== "HEAD") headers["X-CSRFToken"] = getCsrf();
  let res: Response;
  try {
    res = await fetch(`${API}${path}`, { credentials: "include", ...opts, headers });
  } catch {
    throw new ApiError("network_error", "We couldn't reach the server. Check your connection and try again.", {}, 0);
  }
  const text = await res.text();
  let data: unknown = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  if (!res.ok) {
    const err = (data as { error?: { code?: string; message?: string; fields?: Record<string, unknown> } })?.error;
    const fields: FieldErrors = {};
    if (err?.fields) {
      for (const [k, v] of Object.entries(err.fields)) {
        fields[k] = Array.isArray(v) ? String(v[0]) : String(v);
      }
    }
    throw new ApiError(err?.code || "error", err?.message || "Something went wrong. Please try again.", fields, res.status);
  }
  // HTTP 200 with an error envelope (E202 duplicate-registration) is returned
  // to the caller to special-case; it is not thrown.
  return data as T;
}

export async function ensureCsrf(): Promise<void> {
  let res: Response;
  try {
    res = await fetch(`${API}/auth/csrf/`, { credentials: "include" });
  } catch {
    throw new ApiError("network_error", "We couldn't reach the server. Check your connection and try again.", {}, 0);
  }
  if (!res.ok) {
    throw new ApiError("error", "Something went wrong. Please try again.", {}, res.status);
  }
}

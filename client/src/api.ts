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

// ---------- Catalogue types & admin API helpers (Phase 2) ----------

export type CatalogSubcategory = {
  id: number; name: string; slug: string; is_active: boolean;
  price?: { price_paise: number; currency: string; version: number; effective_from: string; status?: string } | null;
};
export type CatalogCategory = {
  id: number; name: string; slug: string; is_active: boolean;
  subcategories?: CatalogSubcategory[];
  updated_by?: string | null; updated_at?: string | null;
};
export type CatalogSkill = { id: number; name: string; slug: string; is_active: boolean };

export type AdminCategory = CatalogCategory;
export type AdminSubcategory = { id: number; name: string; slug: string; category: number; is_active: boolean };
export type AdminSkill = CatalogSkill;

export type ProfilePrice = {
  id: number; scope_type: "category" | "subcategory";
  category: number; subcategory: number | null;
  price_paise: number; currency: string; effective_from: string;
  is_active: boolean; version: number;
  changed_by: number | null; changed_by_name?: string | null;
  created_at?: string | null; updated_at?: string | null;
};
export type PriceResolution =
  | { price_paise: number; currency: string; version: number; effective_from: string; scope: string }
  | { price_paise: null; price_status: "unavailable"; reason: string };

export type PaymentConfiguration = { mode: string; public_key_prefix: string | null; webhook_secret_configured: boolean };
export type PlatformSettings = {
  cv_max_size_mb?: number | null; cv_max_size_bytes?: number | null;
  ticket_attachment_max_size_mb?: number | null; ticket_attachment_max_size_bytes?: number | null;
  allowed_cv_types: string[]; support_email: string;
  ticket_attachments_enabled: boolean; ticket_sla_note: string;
  latest_revision?: number | null; updated_by?: string | null; updated_at?: string | null;
  payment_configuration: PaymentConfiguration;
};
export type PlatformSettingsPatch = {
  cv_max_size_mb?: number; cv_max_size_bytes?: number;
  ticket_attachment_max_size_mb?: number; ticket_attachment_max_size_bytes?: number;
  support_email?: string; ticket_sla_note?: string; ticket_attachments_enabled?: boolean;
};
export type PlatformRevision = {
  revision: number; updated_by: string | null; updated_at: string;
  changed_fields?: Record<string, unknown> | null;
  settings?: Record<string, unknown> | null;
};

export type PageEnvelope<T> = { count: number; next: string | null; previous: string | null; results: T[] };

function pageOrList<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[];
  if (data && typeof data === "object" && Array.isArray((data as { results?: unknown }).results)) {
    return (data as { results: T[] }).results;
  }
  return [];
}

export async function listCategories(q?: { is_active?: boolean; search?: string; ordering?: string }): Promise<PageEnvelope<CatalogCategory>> {
  const params = new URLSearchParams();
  if (q?.is_active !== undefined) params.set("is_active", String(q.is_active));
  if (q?.search) params.set("search", q.search);
  if (q?.ordering) params.set("ordering", q.ordering);
  const data = await api<PageEnvelope<CatalogCategory>>(`/catalog/categories?${params.toString()}`);
  return data;
}
export async function listSkills(q?: { is_active?: boolean; search?: string }): Promise<PageEnvelope<CatalogSkill>> {
  const params = new URLSearchParams();
  if (q?.is_active !== undefined) params.set("is_active", String(q.is_active));
  if (q?.search) params.set("search", q.search);
  const data = await api<PageEnvelope<CatalogSkill>>(`/catalog/skills?${params.toString()}`);
  return data;
}

// admin categories
export async function adminListCategories(): Promise<AdminCategory[]> {
  const data = await api<unknown>("/admin/categories");
  return pageOrList<AdminCategory>(data);
}
export async function adminCreateCategory(body: { name: string }): Promise<AdminCategory> {
  return api<AdminCategory>("/admin/categories", { method: "POST", body: JSON.stringify(body) });
}
export async function adminGetCategory(id: number): Promise<AdminCategory> {
  return api<AdminCategory>(`/admin/categories/${id}`);
}
export async function adminPatchCategory(id: number, body: Partial<{ name: string; is_active: boolean }>): Promise<AdminCategory> {
  return api<AdminCategory>(`/admin/categories/${id}`, { method: "PATCH", body: JSON.stringify(body) });
}
export async function adminDeactivateCategory(id: number): Promise<AdminCategory> {
  return api<AdminCategory>(`/admin/categories/${id}/deactivate`, { method: "POST" });
}
export async function adminDeleteCategory(id: number): Promise<void> {
  await api(`/admin/categories/${id}`, { method: "DELETE" });
}

// admin subcategories
export async function adminListSubcategories(): Promise<AdminSubcategory[]> {
  const data = await api<unknown>("/admin/subcategories");
  return pageOrList<AdminSubcategory>(data);
}
export async function adminCreateSubcategory(body: { name: string; category: number; is_active?: boolean }): Promise<AdminSubcategory> {
  return api<AdminSubcategory>("/admin/subcategories", { method: "POST", body: JSON.stringify(body) });
}
export async function adminGetSubcategory(id: number): Promise<AdminSubcategory> {
  return api<AdminSubcategory>(`/admin/subcategories/${id}`);
}
export async function adminPatchSubcategory(id: number, body: Partial<{ name: string; category: number; is_active: boolean }>): Promise<AdminSubcategory> {
  return api<AdminSubcategory>(`/admin/subcategories/${id}`, { method: "PATCH", body: JSON.stringify(body) });
}
export async function adminDeleteSubcategory(id: number): Promise<void> {
  await api(`/admin/subcategories/${id}`, { method: "DELETE" });
}

// admin skills
export async function adminListSkills(): Promise<AdminSkill[]> {
  const data = await api<unknown>("/admin/skills");
  return pageOrList<AdminSkill>(data);
}
export async function adminCreateSkill(body: { name: string }): Promise<AdminSkill> {
  return api<AdminSkill>("/admin/skills", { method: "POST", body: JSON.stringify(body) });
}
export async function adminGetSkill(id: number): Promise<AdminSkill> {
  return api<AdminSkill>(`/admin/skills/${id}`);
}
export async function adminPatchSkill(id: number, body: Partial<{ name: string; is_active: boolean }>): Promise<AdminSkill> {
  return api<AdminSkill>(`/admin/skills/${id}`, { method: "PATCH", body: JSON.stringify(body) });
}
export async function adminDeleteSkill(id: number): Promise<void> {
  await api(`/admin/skills/${id}`, { method: "DELETE" });
}

// admin profile prices
export async function adminListProfilePrices(): Promise<ProfilePrice[]> {
  const data = await api<unknown>("/admin/profile-prices");
  return pageOrList<ProfilePrice>(data);
}
export async function adminCreateProfilePrice(body: { scope_type: "category" | "subcategory"; category?: number; subcategory?: number; price_paise: number; effective_from: string }): Promise<ProfilePrice> {
  return api<ProfilePrice>("/admin/profile-prices", { method: "POST", body: JSON.stringify(body) });
}
export async function adminGetProfilePrice(id: number): Promise<ProfilePrice> {
  return api<ProfilePrice>(`/admin/profile-prices/${id}`);
}
export async function adminPatchProfilePrice(id: number, body: { is_active: boolean }): Promise<ProfilePrice> {
  return api<ProfilePrice>(`/admin/profile-prices/${id}`, { method: "PATCH", body: JSON.stringify(body) });
}
export async function adminResolvePrice(q: { category?: number; subcategory?: number; at?: string }): Promise<PriceResolution> {
  const params = new URLSearchParams();
  if (q.category !== undefined) params.set("category", String(q.category));
  if (q.subcategory !== undefined) params.set("subcategory", String(q.subcategory));
  if (q.at) params.set("at", q.at);
  return api<PriceResolution>(`/admin/profile-prices/resolve?${params.toString()}`);
}

// admin platform settings
export async function getPlatformSettings(): Promise<PlatformSettings> {
  return api<PlatformSettings>("/admin/platform-settings");
}
export async function patchPlatformSettings(body: PlatformSettingsPatch): Promise<PlatformSettings> {
  return api<PlatformSettings>("/admin/platform-settings", { method: "PATCH", body: JSON.stringify(body) });
}
export async function listPlatformRevisions(): Promise<PageEnvelope<PlatformRevision>> {
  const data = await api<PageEnvelope<PlatformRevision>>("/admin/platform-settings/revisions");
  return data;
}
export async function getPlatformRevision(n: number): Promise<PlatformRevision> {
  return api<PlatformRevision>(`/admin/platform-settings/revisions/${n}`);
}

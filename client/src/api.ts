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
};
export type CatalogSkill = { id: number; name: string; slug: string; is_active: boolean };

export type AdminCategory = CatalogCategory;
export type AdminSubcategory = { id: number; name: string; slug: string; category: number; is_active: boolean };
export type AdminSkill = CatalogSkill;

export type ProfilePrice = {
  id: number; scope_type: "category" | "subcategory";
  category: number | null; subcategory: number | null;
  category_name?: string | null; subcategory_name?: string | null;
  price_paise: number; currency: string; effective_from: string;
  is_active: boolean; version: number;
  changed_by: number | null; changed_by_name?: string | null;
  created_at?: string | null; updated_at?: string | null;
};
// Mirrors ProfilePriceResolveSerializer (server/apps/pricing/serializers.py):
// parent category is resolved through the subcategory for subcategory scopes.
// Unresolvable prices reject with 409 code "price_unavailable" (ApiError).
export type PriceResolution = {
  scope_type: "category" | "subcategory";
  price_paise: number; currency: string; version: number;
  category: number | null; subcategory: number | null;
  category_name: string | null; subcategory_name: string | null;
  effective_from: string;
};

export type PaymentConfiguration = { mode: string; public_key_prefix: string | null; webhook_secret_configured: boolean };
// Mirrors PlatformSettingSerializer (server/apps/core/serializers.py).
export type PlatformSettings = {
  id: number;
  cv_max_size_bytes: number;
  ticket_attachment_max_size_bytes: number;
  allowed_cv_types: string[]; support_email: string;
  ticket_attachments_enabled: boolean; ticket_sla_note: string;
  updated_at?: string | null;
  payment_configuration?: PaymentConfiguration;
};
export type PlatformSettingsPatch = {
  cv_max_size_bytes?: number;
  ticket_attachment_max_size_bytes?: number;
  allowed_cv_types?: string[];
  support_email?: string; ticket_sla_note?: string; ticket_attachments_enabled?: boolean;
};
export type PlatformSettingsPatchResponse = { settings: PlatformSettings; revision: number };
// Mirrors SettingRevisionSerializer (server/apps/core/serializers.py:90-103).
export type PlatformRevision = {
  revision: number;
  values: Record<string, unknown> | null;
  changed_keys: string[];
  changed_by: number | string | null;
  change_reason: string | null;
  changed_at: string;
};

export type PageEnvelope<T> = { count: number; next: string | null; previous: string | null; results: T[] };

function pageOrList<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[];
  if (data && typeof data === "object" && Array.isArray((data as { results?: unknown }).results)) {
    return (data as { results: T[] }).results;
  }
  return [];
}

function relativizeNext(next: string): string {
  try {
    const u = new URL(next);
    let p = `${u.pathname}${u.search}`;
    if (p.startsWith("/api/v1/")) p = p.slice("/api/v1".length);
    else if (p === "/api/v1") p = "/";
    return p.startsWith("/") ? p : `/${p}`;
  } catch {
    return next;
  }
}

/** Follow DRF pagination (next links) and return every row. Page size 50. */
export async function fetchAllPages<T>(path: string): Promise<T[]> {
  const out: T[] = [];
  let current: string | null = path;
  for (let i = 0; i < 50 && current; i += 1) {
    const data: unknown = await api<unknown>(current);
    if (Array.isArray(data)) {
      out.push(...(data as T[]));
      break;
    }
    const env = data as PageEnvelope<T>;
    if (env && Array.isArray(env.results)) {
      out.push(...env.results);
      current = env.next ? relativizeNext(env.next) : null;
    } else {
      out.push(...pageOrList<T>(data));
      break;
    }
  }
  return out;
}

function listParams(q?: { is_active?: boolean; search?: string; ordering?: string }): string {
  const params = new URLSearchParams({ page_size: "50" });
  if (q?.is_active !== undefined) params.set("is_active", String(q.is_active));
  if (q?.search) params.set("search", q.search);
  if (q?.ordering) params.set("ordering", q.ordering);
  return params.toString();
}

export async function listCategories(q?: { is_active?: boolean; search?: string; ordering?: string }): Promise<PageEnvelope<CatalogCategory>> {
  const data = await api<PageEnvelope<CatalogCategory>>(`/catalog/categories?${listParams(q)}`);
  return data;
}
export async function listSkills(q?: { is_active?: boolean; search?: string }): Promise<PageEnvelope<CatalogSkill>> {
  const data = await api<PageEnvelope<CatalogSkill>>(`/catalog/skills?${listParams(q)}`);
  return data;
}
export async function listSubcategories(q?: { is_active?: boolean; search?: string }): Promise<PageEnvelope<AdminSubcategory>> {
  const data = await api<PageEnvelope<AdminSubcategory>>(`/catalog/subcategories?${listParams(q)}`);
  return data;
}

// admin categories
export async function adminListCategories(q?: { is_active?: boolean }): Promise<AdminCategory[]> {
  return fetchAllPages<AdminCategory>(`/catalog/categories?${listParams(q)}`);
}
export async function adminCreateCategory(body: { name: string; slug: string; is_active?: boolean }): Promise<AdminCategory> {
  return api<AdminCategory>("/catalog/categories", { method: "POST", body: JSON.stringify(body) });
}
export async function adminGetCategory(id: number): Promise<AdminCategory> {
  return api<AdminCategory>(`/catalog/categories/${id}`);
}
export async function adminPatchCategory(id: number, body: Partial<{ name: string; slug: string; is_active: boolean }>): Promise<AdminCategory> {
  return api<AdminCategory>(`/catalog/categories/${id}`, { method: "PATCH", body: JSON.stringify(body) });
}

// admin subcategories (slug immutable after create: never sent on PATCH)
export async function adminListSubcategories(q?: { is_active?: boolean }): Promise<AdminSubcategory[]> {
  return fetchAllPages<AdminSubcategory>(`/catalog/subcategories?${listParams(q)}`);
}
export async function adminCreateSubcategory(body: { name: string; slug: string; category: number; is_active?: boolean }): Promise<AdminSubcategory> {
  return api<AdminSubcategory>("/catalog/subcategories", { method: "POST", body: JSON.stringify(body) });
}
export async function adminGetSubcategory(id: number): Promise<AdminSubcategory> {
  return api<AdminSubcategory>(`/catalog/subcategories/${id}`);
}
export async function adminPatchSubcategory(id: number, body: Partial<{ name: string; category: number; is_active: boolean }>): Promise<AdminSubcategory> {
  return api<AdminSubcategory>(`/catalog/subcategories/${id}`, { method: "PATCH", body: JSON.stringify(body) });
}

// admin skills (slug immutable after create: never sent on PATCH)
export async function adminListSkills(q?: { is_active?: boolean }): Promise<AdminSkill[]> {
  return fetchAllPages<AdminSkill>(`/catalog/skills?${listParams(q)}`);
}
export async function adminCreateSkill(body: { name: string; slug: string; is_active?: boolean }): Promise<AdminSkill> {
  return api<AdminSkill>("/catalog/skills", { method: "POST", body: JSON.stringify(body) });
}
export async function adminGetSkill(id: number): Promise<AdminSkill> {
  return api<AdminSkill>(`/catalog/skills/${id}`);
}
export async function adminPatchSkill(id: number, body: Partial<{ name: string; is_active: boolean }>): Promise<AdminSkill> {
  return api<AdminSkill>(`/catalog/skills/${id}`, { method: "PATCH", body: JSON.stringify(body) });
}

// admin profile prices
export async function adminListProfilePrices(q?: { is_active?: boolean }): Promise<ProfilePrice[]> {
  return fetchAllPages<ProfilePrice>(`/pricing/profile-prices?${listParams(q)}`);
}
export async function adminCreateProfilePrice(body: { scope_type: "category" | "subcategory"; category?: number | null; subcategory?: number | null; price_paise: number; effective_from: string }): Promise<ProfilePrice> {
  return api<ProfilePrice>("/pricing/profile-prices", { method: "POST", body: JSON.stringify(body) });
}
export async function adminGetProfilePrice(id: number): Promise<ProfilePrice> {
  return api<ProfilePrice>(`/pricing/profile-prices/${id}`);
}
export async function adminPatchProfilePrice(id: number, body: { is_active: boolean }): Promise<ProfilePrice> {
  return api<ProfilePrice>(`/pricing/profile-prices/${id}`, { method: "PATCH", body: JSON.stringify(body) });
}
export async function adminResolvePrice(q: { category?: number; subcategory?: number; at?: string }): Promise<PriceResolution> {
  const params = new URLSearchParams();
  if (q.category !== undefined) params.set("category", String(q.category));
  if (q.subcategory !== undefined) params.set("subcategory", String(q.subcategory));
  if (q.at) params.set("at", q.at);
  return api<PriceResolution>(`/pricing/resolve?${params.toString()}`);
}

// admin platform settings
export async function getPlatformSettings(): Promise<PlatformSettings> {
  return api<PlatformSettings>("/platform/settings");
}
export async function patchPlatformSettings(body: PlatformSettingsPatch): Promise<PlatformSettingsPatchResponse> {
  return api<PlatformSettingsPatchResponse>("/platform/settings", { method: "PATCH", body: JSON.stringify(body) });
}
export async function listPlatformRevisions(): Promise<PlatformRevision[]> {
  return fetchAllPages<PlatformRevision>("/platform/settings/revisions?page_size=50");
}
export async function getPlatformRevision(n: number): Promise<PlatformRevision> {
  return api<PlatformRevision>(`/platform/settings/revisions/${n}`);
}

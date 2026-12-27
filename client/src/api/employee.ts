import { api } from "../api";

export type Experience = { id: number; company: string; title: string; start_date: string; end_date?: string | null; description?: string };
export type Education = { id: number; institution: string; degree: string; start_date: string; end_date?: string | null };
export type EmployeeProfile = { id: number; headline?: string; summary?: string; city?: string; country?: string; experience_months?: number; expected_salary_paise?: number; job_status?: string; visibility?: string; confirmed_at?: string | null; completion_percent?: number; category?: number | null; subcategory?: number | null };
export type CV = { id: number; version: number; extraction_status: string; original_filename?: string; size_bytes?: number };
export type Extraction = { extracted_fields: Record<string, unknown>; suggested_category: number | null; confidence: number | null; ml_model_version: string | null };
export type Dashboard = { completion_percent: number; profile_status: string; next_step: string; cv_status: string | null };

export const getEmployeeProfile = () => api<EmployeeProfile>("/me/profile");
export const patchEmployeeProfile = (b: Partial<EmployeeProfile>) => api<EmployeeProfile>("/me/profile", { method: "PATCH", body: JSON.stringify(b) });

export const listExperience = () => api<Experience[]>("/me/experience");
export const createExperience = (b: Omit<Experience, "id">) => api<Experience>("/me/experience", { method: "POST", body: JSON.stringify(b) });
export const patchExperience = (id: number, b: Partial<Experience>) => api<Experience>(`/me/experience/${id}`, { method: "PATCH", body: JSON.stringify(b) });
export const deleteExperience = (id: number) => api<void>(`/me/experience/${id}`, { method: "DELETE" });

export const listEducation = () => api<Education[]>("/me/education");
export const createEducation = (b: Omit<Education, "id">) => api<Education>("/me/education", { method: "POST", body: JSON.stringify(b) });
export const patchEducation = (id: number, b: Partial<Education>) => api<Education>(`/me/education/${id}`, { method: "PATCH", body: JSON.stringify(b) });
export const deleteEducation = (id: number) => api<void>(`/me/education/${id}`, { method: "DELETE" });

export const createCVUploadIntent = (filename: string, content_type: string, size_bytes: number) =>
  api<{ intent_id: string; url: string; fields: Record<string, string> }>("/me/cv/upload-intent", { method: "POST", body: JSON.stringify({ filename, content_type, size_bytes }) });

export const confirmCVUpload = (intent_id: string) =>
  api<CV>("/me/cv/confirm-upload", { method: "POST", body: JSON.stringify({ intent_id }) });

export const listCVs = () => api<CV[]>("/me/cv");
export const getCVExtraction = () => api<Extraction>("/me/cv/extraction");
export const patchCVExtraction = (b: Partial<Extraction>) => api<Extraction>("/me/cv/extraction", { method: "PATCH", body: JSON.stringify(b) });

export const confirmProfile = (category_id?: number) =>
  api<EmployeeProfile>("/me/profile/confirm", { method: "POST", body: JSON.stringify(category_id ? { category_id } : {}) });

export const getDashboard = () => api<Dashboard>("/me/dashboard");
export const patchVisibility = (visibility: string) =>
  api<{ visibility: string }>("/me/visibility", { method: "PATCH", body: JSON.stringify({ visibility }) });
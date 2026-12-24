import { useEffect, useRef, useState, type FormEvent } from "react";
import { Alert, ErrorSummary } from "../ui/feedback";
import { Button, Field, Input, Textarea, describedBy } from "../ui/controls";
import { api, ensureCsrf, ApiError } from "../../api";

export type ProfileData = {
  id: number;
  email: string;
  full_name: string;
  phone: string;
  role: string;
  is_active: boolean;
  date_joined: string;
  last_login: string | null;
  headline?: string | null;
  summary?: string | null;
  city?: string | null;
  country?: string | null;
  experience_months?: number | null;
  expected_salary_paise?: number | null;
  job_status?: string | null;
  company_name?: string | null;
  contact_person?: string | null;
  contact_email?: string | null;
  phone_profile?: string | null;
  address?: string | null;
  website?: string | null;
  industry?: string | null;
  description?: string | null;
};

type FormState = {
  full_name: string;
  phone: string;
  headline: string;
  summary: string;
  city: string;
  country: string;
  experience_months: string;
  expected_salary_paise: string;
  job_status: string;
  company_name: string;
  contact_person: string;
  contact_email: string;
  phone_profile: string;
  address: string;
  website: string;
  industry: string;
  description: string;
};

type FormStatus = "idle" | "submitting" | "error" | "success";

function toForm(p: ProfileData): FormState {
  return {
    full_name: p.full_name,
    phone: p.phone || "",
    headline: p.headline ?? "",
    summary: p.summary ?? "",
    city: p.city ?? "",
    country: p.country ?? "",
    experience_months: p.experience_months != null ? String(p.experience_months) : "",
    expected_salary_paise: p.expected_salary_paise != null ? String(Math.round(p.expected_salary_paise / 100)) : "",
    job_status: p.job_status ?? "",
    company_name: p.company_name ?? "",
    contact_person: p.contact_person ?? "",
    contact_email: p.contact_email ?? "",
    phone_profile: p.phone_profile ?? "",
    address: p.address ?? "",
    website: p.website ?? "",
    industry: p.industry ?? "",
    description: p.description ?? "",
  };
}

const FIELD_IDS = {
  full_name: "sp-full_name",
  phone: "sp-phone",
  headline: "sp-headline",
  summary: "sp-summary",
  city: "sp-city",
  country: "sp-country",
  experience_months: "sp-experience_months",
  expected_salary_paise: "sp-expected_salary_paise",
  job_status: "sp-job_status",
  company_name: "sp-company_name",
  contact_person: "sp-contact_person",
  contact_email: "sp-contact_email",
  phone_profile: "sp-phone_profile",
  address: "sp-address",
  website: "sp-website",
  industry: "sp-industry",
  description: "sp-description",
} as const;

export default function ProfileEditForm({
  profile,
  onUpdated,
}: {
  profile: ProfileData;
  onUpdated?: (p: ProfileData) => void;
}) {
  const [form, setForm] = useState<FormState>(() => toForm(profile));
  const [fieldErrs, setFieldErrs] = useState<Record<string, string>>({});
  const [summary, setSummary] = useState<{ label: string; fieldId?: string }[]>([]);
  const [status, setStatus] = useState<FormStatus>("idle");

  // Re-sync local form only when the authoritative profile prop materially changes.
  const prevProfileRef = useRef<string | null>(null);
  useEffect(() => {
    const sig = JSON.stringify({ id: profile.id, profile });
    if (prevProfileRef.current === null || prevProfileRef.current !== sig) {
      prevProfileRef.current = sig;
      // eslint-disable-next-line react/set-state-in-effect
      setForm(toForm(profile));
    }
  }, [profile]);

  const initial = toForm(profile);
  const dirty = (Object.keys(initial) as (keyof FormState)[]).some((key) => form[key] !== initial[key]);

  function update<K extends keyof FormState>(key: K, value: string) {
    setForm((prev) => ({ ...prev, [key]: value }));
    if (fieldErrs[key]) {
      setFieldErrs((prev) => {
        const next = { ...prev };
        delete next[key];
        return next;
      });
    }
  }

  function resetForm() {
    setForm(toForm(profile));
    setFieldErrs({});
    setSummary([]);
    setStatus("idle");
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setFieldErrs({});
    setSummary([]);

    const payload: Record<string, unknown> = {};
    if (form.full_name !== profile.full_name) payload.full_name = form.full_name.trim();
    if (form.phone !== (profile.phone || "")) payload.phone = form.phone.trim();
    if (profile.role === "employee") {
      if (form.headline !== (profile.headline ?? "")) payload.headline = form.headline;
      if (form.summary !== (profile.summary ?? "")) payload.summary = form.summary;
      if (form.city !== (profile.city ?? "")) payload.city = form.city;
      if (form.country !== (profile.country ?? "")) payload.country = form.country;
      if (form.experience_months !== (profile.experience_months != null ? String(profile.experience_months) : "")) {
        payload.experience_months = form.experience_months.trim() === "" ? null : parseInt(form.experience_months, 10) || null;
      }
      if (form.expected_salary_paise !== (profile.expected_salary_paise != null ? String(Math.round(profile.expected_salary_paise / 100)) : "")) {
        payload.expected_salary_paise = form.expected_salary_paise.trim() === "" ? null : (parseInt(form.expected_salary_paise, 10) * 100) || null;
      }
      if (form.job_status !== (profile.job_status ?? "")) payload.job_status = form.job_status;
    } else if (profile.role === "employer") {
      if (form.company_name !== (profile.company_name ?? "")) payload.company_name = form.company_name;
      if (form.contact_person !== (profile.contact_person ?? "")) payload.contact_person = form.contact_person;
      if (form.contact_email !== (profile.contact_email ?? "")) payload.contact_email = form.contact_email;
      if (form.phone_profile !== (profile.phone_profile ?? "")) payload.phone_profile = form.phone_profile;
      if (form.address !== (profile.address ?? "")) payload.address = form.address;
      if (form.website !== (profile.website ?? "")) payload.website = form.website;
      if (form.industry !== (profile.industry ?? "")) payload.industry = form.industry;
      if (form.description !== (profile.description ?? "")) payload.description = form.description;
    }

    if (Object.keys(payload).length === 0) {
      setStatus("idle");
      return;
    }

    setStatus("submitting");
    try {
      await ensureCsrf();
      const data = await api<ProfileData>("/auth/me/profile", {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      setStatus("success");
      onUpdated?.(data);
    } catch (err) {
      setStatus("error");
      if (err instanceof ApiError) {
        if (Object.keys(err.fields).length) {
          setFieldErrs(err.fields);
          setSummary(Object.entries(err.fields).map(([key, message]) => ({
            label: message,
            fieldId: key in FIELD_IDS ? FIELD_IDS[key as keyof typeof FIELD_IDS] : undefined,
          })));
        } else {
          setSummary([{ label: err.message }]);
        }
      } else {
        setSummary([{ label: "Couldn't update your profile. Please try again." }]);
      }
    }
  }

  const isEmployee = profile.role === "employee";
  const isEmployer = profile.role === "employer";
  const hasFieldErrors = Object.keys(fieldErrs).length > 0;

  return (
    <form onSubmit={submit} noValidate>
      <ErrorSummary items={summary} />
      {hasFieldErrors && (
        <div className="mb-16">
          <Alert variant="err" icon="alert">
            Please fix the fields marked below and try again.
          </Alert>
        </div>
      )}
      {status === "success" && (
        <div className="mb-16"><Alert variant="ok" icon="check">Profile updated.</Alert></div>
      )}

      <Field id={FIELD_IDS.full_name} label="Full name" required error={fieldErrs.full_name}>
        <Input
          id={FIELD_IDS.full_name}
          type="text"
          autoComplete="name"
          value={form.full_name}
          onChange={(e) => update("full_name", e.target.value)}
          invalid={!!fieldErrs.full_name}
          aria-describedby={describedBy(FIELD_IDS.full_name, !!fieldErrs.full_name, false)}
        />
      </Field>
      <Field id={FIELD_IDS.phone} label="Phone" error={fieldErrs.phone}>
        <Input
          id={FIELD_IDS.phone}
          type="tel"
          autoComplete="tel"
          value={form.phone}
          onChange={(e) => update("phone", e.target.value)}
          invalid={!!fieldErrs.phone}
          aria-describedby={describedBy(FIELD_IDS.phone, !!fieldErrs.phone, false)}
        />
      </Field>

      {isEmployee && (
        <>
          <Field id={FIELD_IDS.headline} label="Headline" error={fieldErrs.headline}>
            <Input
              id={FIELD_IDS.headline}
              type="text"
              value={form.headline}
              onChange={(e) => update("headline", e.target.value)}
              invalid={!!fieldErrs.headline}
              aria-describedby={describedBy(FIELD_IDS.headline, !!fieldErrs.headline, false)}
            />
          </Field>
          <Field id={FIELD_IDS.summary} label="Summary" error={fieldErrs.summary}>
            <Textarea
              id={FIELD_IDS.summary}
              value={form.summary}
              onChange={(e) => update("summary", e.target.value)}
              invalid={!!fieldErrs.summary}
              aria-describedby={describedBy(FIELD_IDS.summary, !!fieldErrs.summary, false)}
            />
          </Field>
          <div className="frow gap-12">
            <Field id={FIELD_IDS.city} label="City" error={fieldErrs.city}>
              <Input
                id={FIELD_IDS.city}
                type="text"
                value={form.city}
                onChange={(e) => update("city", e.target.value)}
                invalid={!!fieldErrs.city}
                aria-describedby={describedBy(FIELD_IDS.city, !!fieldErrs.city, false)}
              />
            </Field>
            <Field id={FIELD_IDS.country} label="Country" error={fieldErrs.country}>
              <Input
                id={FIELD_IDS.country}
                type="text"
                value={form.country}
                onChange={(e) => update("country", e.target.value)}
                invalid={!!fieldErrs.country}
                aria-describedby={describedBy(FIELD_IDS.country, !!fieldErrs.country, false)}
              />
            </Field>
          </div>
          <div className="frow gap-12">
            <Field id={FIELD_IDS.experience_months} label="Experience (months)" error={fieldErrs.experience_months}>
              <Input
                id={FIELD_IDS.experience_months}
                type="number"
                value={form.experience_months}
                onChange={(e) => update("experience_months", e.target.value)}
                invalid={!!fieldErrs.experience_months}
                aria-describedby={describedBy(FIELD_IDS.experience_months, !!fieldErrs.experience_months, false)}
              />
            </Field>
            <Field id={FIELD_IDS.expected_salary_paise} label="Expected salary (INR)" error={fieldErrs.expected_salary_paise}>
              <Input
                id={FIELD_IDS.expected_salary_paise}
                type="number"
                value={form.expected_salary_paise}
                onChange={(e) => update("expected_salary_paise", e.target.value)}
                invalid={!!fieldErrs.expected_salary_paise}
                aria-describedby={describedBy(FIELD_IDS.expected_salary_paise, !!fieldErrs.expected_salary_paise, false)}
              />
            </Field>
          </div>
          <Field id={FIELD_IDS.job_status} label="Job status" error={fieldErrs.job_status}>
            <Input
              id={FIELD_IDS.job_status}
              type="text"
              value={form.job_status}
              onChange={(e) => update("job_status", e.target.value)}
              invalid={!!fieldErrs.job_status}
              aria-describedby={describedBy(FIELD_IDS.job_status, !!fieldErrs.job_status, false)}
            />
          </Field>
        </>
      )}

      {isEmployer && (
        <>
          <Field id={FIELD_IDS.company_name} label="Company name" error={fieldErrs.company_name}>
            <Input
              id={FIELD_IDS.company_name}
              type="text"
              value={form.company_name}
              onChange={(e) => update("company_name", e.target.value)}
              invalid={!!fieldErrs.company_name}
              aria-describedby={describedBy(FIELD_IDS.company_name, !!fieldErrs.company_name, false)}
            />
          </Field>
          <Field id={FIELD_IDS.contact_person} label="Contact person" error={fieldErrs.contact_person}>
            <Input
              id={FIELD_IDS.contact_person}
              type="text"
              value={form.contact_person}
              onChange={(e) => update("contact_person", e.target.value)}
              invalid={!!fieldErrs.contact_person}
              aria-describedby={describedBy(FIELD_IDS.contact_person, !!fieldErrs.contact_person, false)}
            />
          </Field>
          <Field id={FIELD_IDS.contact_email} label="Contact email" error={fieldErrs.contact_email}>
            <Input
              id={FIELD_IDS.contact_email}
              type="email"
              autoComplete="email"
              value={form.contact_email}
              onChange={(e) => update("contact_email", e.target.value)}
              invalid={!!fieldErrs.contact_email}
              aria-describedby={describedBy(FIELD_IDS.contact_email, !!fieldErrs.contact_email, false)}
            />
          </Field>
          <Field id={FIELD_IDS.phone_profile} label="Phone" error={fieldErrs.phone_profile}>
            <Input
              id={FIELD_IDS.phone_profile}
              type="tel"
              autoComplete="tel"
              value={form.phone_profile}
              onChange={(e) => update("phone_profile", e.target.value)}
              invalid={!!fieldErrs.phone_profile}
              aria-describedby={describedBy(FIELD_IDS.phone_profile, !!fieldErrs.phone_profile, false)}
            />
          </Field>
          <Field id={FIELD_IDS.address} label="Address" error={fieldErrs.address}>
            <Input
              id={FIELD_IDS.address}
              type="text"
              value={form.address}
              onChange={(e) => update("address", e.target.value)}
              invalid={!!fieldErrs.address}
              aria-describedby={describedBy(FIELD_IDS.address, !!fieldErrs.address, false)}
            />
          </Field>
          <Field id={FIELD_IDS.website} label="Website" error={fieldErrs.website}>
            <Input
              id={FIELD_IDS.website}
              type="url"
              value={form.website}
              onChange={(e) => update("website", e.target.value)}
              invalid={!!fieldErrs.website}
              aria-describedby={describedBy(FIELD_IDS.website, !!fieldErrs.website, false)}
            />
          </Field>
          <Field id={FIELD_IDS.industry} label="Industry" error={fieldErrs.industry}>
            <Input
              id={FIELD_IDS.industry}
              type="text"
              value={form.industry}
              onChange={(e) => update("industry", e.target.value)}
              invalid={!!fieldErrs.industry}
              aria-describedby={describedBy(FIELD_IDS.industry, !!fieldErrs.industry, false)}
            />
          </Field>
          <Field id={FIELD_IDS.description} label="Description" error={fieldErrs.description}>
            <Textarea
              id={FIELD_IDS.description}
              value={form.description}
              onChange={(e) => update("description", e.target.value)}
              invalid={!!fieldErrs.description}
              aria-describedby={describedBy(FIELD_IDS.description, !!fieldErrs.description, false)}
            />
          </Field>
        </>
      )}

      <div className="row mt-20 gap-10">
        <Button variant="pri" type="submit" disabled={!dirty || status === "submitting"}>
          {status === "submitting" ? "Saving…" : "Save changes"}
        </Button>
        <Button variant="sec" onClick={resetForm} disabled={status === "submitting"}>Reset</Button>
      </div>
    </form>
  );
}

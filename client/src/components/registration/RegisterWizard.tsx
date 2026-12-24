import { useState, type FormEvent, type ReactNode } from "react";
import WizardShell from "../../layouts/WizardShell";
import { Alert, Badge, ErrorSummary, Lockbox, type SummaryItem } from "../ui/feedback";
import { Button, Checkbox, Field, Input } from "../ui/controls";
import Icon from "../ui/Icon";
import { ApiError, api, ensureCsrf } from "../../api";
import { Link, navigate } from "../../router";

export type LaterItem = { title: string; text: string; icon: "file" | "tag" | "up" | "set" | "brief" | "users" | "card" };

export type RegisterWizardProps = {
  steps: { label: string }[];
  idmap: Record<string, string>;
  later: LaterItem[];
  sideTitle: string;
  sideFoot: string;
  title: string;
  footNote: string;
  totalLabel: number;
  endpoint: string;
  accountHeading: string;
  emailLabel: string;
  emailPlaceholder: string;
  fullNameLabel: string;
  hasCompany: boolean;
  doneContent: ReactNode;
  doneAlert: ReactNode;
  skipRange: [number, number];
};

export default function RegisterWizard(props: RegisterWizardProps) {
  const { steps, idmap, later, sideTitle, sideFoot, title, footNote, totalLabel, endpoint, accountHeading, emailLabel, emailPlaceholder, fullNameLabel, hasCompany, doneContent, doneAlert, skipRange } = props;
  const [step, setStep] = useState(0);
  const initialForm = hasCompany
    ? { full_name: "", email: "", password: "", password2: "", accept_terms: false, company_name: "" }
    : { full_name: "", email: "", password: "", password2: "", accept_terms: false };
  const [form, setForm] = useState<any>(initialForm);
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [summary, setSummary] = useState<SummaryItem[]>([]);
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f: any) => ({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  function validate(): Record<string, string> {
    const e: Record<string, string> = {};
    if (!form.full_name.trim()) e.full_name = "Enter your full name";
    if (!form.email.trim()) e.email = hasCompany ? "Enter your work email" : "Enter your email address";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) e.email = "Enter a valid email address";
    if (!form.password) e.password = "Enter a password";
    else if (form.password.length < 8) e.password = "Password must be at least 8 characters";
    if (!form.password2) e.password2 = "Confirm your password";
    else if (form.password && form.password2 !== form.password) e.password2 = "Passwords do not match";
    if (hasCompany && !form.company_name.trim()) e.company_name = "Enter your company name";
    if (!form.accept_terms) e.accept_terms = "Accept the Terms and Privacy Policy to continue";
    return e;
  }

  function showErrors(e: Record<string, string>) {
    setErrs(e);
    setSummary(Object.entries(e).map(([k, v]) => ({ label: v, fieldId: idmap[k] })));
  }

  async function submitAccount(ev?: FormEvent) {
    ev?.preventDefault();
    setInfo("");
    const client = validate();
    if (Object.keys(client).length) { showErrors(client); return; }
    setErrs({}); setSummary([]); setLoading(true);
    try {
      await ensureCsrf();
      const res = await api<{ error?: { code?: string }; user?: unknown }>(endpoint, {
        method: "POST",
        body: JSON.stringify({ ...form, email: form.email.trim() }),
      });
      if (res?.error?.code === "E202") {
        setInfo("If an account exists for this email, you'll receive next steps.");
        return;
      }
      navigate(`/verify-email?email=${encodeURIComponent(form.email.trim())}`);
    } catch (err) {
      if (err instanceof ApiError && Object.keys(err.fields).length) {
        const e: Record<string, string> = {};
        const items: SummaryItem[] = [];
        for (const [k, v] of Object.entries(err.fields)) {
          const key = k === "non_field_errors" ? "email" : k;
          e[key] = v;
          items.push({ label: v, fieldId: idmap[key] });
        }
        setErrs(e); setSummary(items);
      } else if (err instanceof ApiError) {
        setSummary([{ label: err.message }]);
      } else {
        setSummary([{ label: "We couldn't create your account. Please try again." }]);
      }
    } finally { setLoading(false); }
  }

  const isDone = step === steps.length - 1;
  const laterItem = laterArr(later, step);
  const [, skipMax] = skipRange;

  return (
    <WizardShell
      sideTitle={sideTitle}
      sideFoot={sideFoot}
      steps={steps}
      step={step}
      totalLabel={totalLabel}
      title={title}
      footNote={footNote}
      hideFooter={isDone}
      onBack={step > 0 ? () => setStep((s) => s - 1) : null}
      onSkip={step >= 1 && step <= skipMax ? () => setStep((s) => s + 1) : null}
      onNext={step === 0 ? () => void submitAccount() : step >= 1 && step <= skipMax ? () => setStep((s) => s + 1) : undefined}
      nextLabel={step === 0 ? (loading ? "Creating…" : "Create account") : "Continue"}
      nextDisabled={loading}
    >
      <ErrorSummary items={summary} />
      {info && (
        <Alert variant="info" icon="shield" style={{ marginBottom: 16 }}>
          <b>If an account exists for this email, you'll receive next steps.</b> Check your inbox — or head to log in if you already have an account.
        </Alert>
      )}

      {step === 0 && (
        <form onSubmit={submitAccount} noValidate>
          <section className="reg-step">
            <h3 style={{ marginBottom: 4 }}>{accountHeading}</h3>
            <div className="frow">
              <Field id={idmap.full_name} label={fullNameLabel} required error={errs.full_name}>
                <Input id={idmap.full_name} autoComplete="name" placeholder={fullNameLabel} value={form.full_name} onChange={set("full_name")} invalid={!!errs.full_name} aria-describedby={errs.full_name ? `err-${idmap.full_name}` : undefined} />
              </Field>
              <Field id={idmap.email} label={emailLabel} required error={errs.email}>
                <Input id={idmap.email} type="email" autoComplete="email" placeholder={emailPlaceholder} value={form.email} onChange={set("email")} invalid={!!errs.email} aria-describedby={errs.email ? `err-${idmap.email}` : undefined} />
              </Field>
            </div>
            <div className="frow">
              <Field id={idmap.password} label="Password" required error={errs.password}>
                <Input id={idmap.password} type="password" autoComplete="new-password" placeholder="8+ characters" value={form.password} onChange={set("password")} invalid={!!errs.password} aria-describedby={errs.password ? `err-${idmap.password}` : undefined} />
              </Field>
              <Field id={idmap.password2} label="Confirm password" required error={errs.password2}>
                <Input id={idmap.password2} type="password" autoComplete="new-password" placeholder="Repeat it" value={form.password2} onChange={set("password2")} invalid={!!errs.password2} aria-describedby={errs.password2 ? `err-${idmap.password2}` : undefined} />
              </Field>
            </div>
            {hasCompany && (
              <Field id={idmap.company_name} label="Company name" required error={errs.company_name}>
                <Input id={idmap.company_name} autoComplete="organization" placeholder="Company name" value={form.company_name} onChange={set("company_name")} invalid={!!errs.company_name} aria-describedby={errs.company_name ? `err-${idmap.company_name}` : undefined} />
              </Field>
            )}
            <Checkbox id={idmap.accept_terms} checked={form.accept_terms} onChange={set("accept_terms")} invalid={!!errs.accept_terms} describedById={errs.accept_terms ? `err-${idmap.accept_terms}` : undefined}>
              I agree to the <Link to="/terms">Terms</Link> and <Link to="/privacy">Privacy Policy</Link>{hasCompany ? "." : ", including CV processing for extraction & categorisation."} <span className="req">*</span>
            </Checkbox>
            {errs.accept_terms && <p className="err" id={`err-${idmap.accept_terms}`} role="alert"><Icon name="alert" size="sm" /> <span>{errs.accept_terms}</span></p>}
          </section>
        </form>
      )}

      {laterItem && step >= 1 && step <= skipMax && (
        <section className="reg-step">
          <div className="spread"><h3>{laterItem.title}</h3><Badge variant="warn">Skipped — do later</Badge></div>
          <div style={{ marginTop: 14 }}>
            <Lockbox icon={laterItem.icon} title="Available in a later phase">
              <p className="small" style={{ marginTop: 6 }}>{laterItem.text} Use “Do this later” or “Continue” — skipping never blocks you from logging in.</p>
            </Lockbox>
          </div>
        </section>
      )}

      {isDone && (
        <section className="reg-step">
          {doneContent}
          {doneAlert}
          <div className="row">
            <Button variant="pri" href="/auth/me/profile">Complete profile</Button>
            <Button variant="sec" href="/login">Log in</Button>
          </div>
        </section>
      )}
    </WizardShell>
  );
}

function laterArr(later: LaterItem[], step: number): LaterItem | undefined {
  return later[step - 1];
}
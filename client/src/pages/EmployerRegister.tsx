import { useState, type FormEvent } from "react";
import WizardShell from "../layouts/WizardShell";
import { Alert, Badge, ErrorSummary, Lockbox, type SummaryItem } from "../components/ui/feedback";
import { Button, Checkbox, Field, Input } from "../components/ui/controls";
import Icon from "../components/ui/Icon";
import { ApiError, api, ensureCsrf } from "../api";
import { Link, navigate } from "../router";

const STEPS = [
  { label: "Account" },
  { label: "Company basics" },
  { label: "Hiring profile" },
  { label: "Contact & about" },
  { label: "Done" },
];

const IDMAP: Record<string, string> = {
  full_name: "r-cname", email: "r-email", password: "r-pass", password2: "r-pass2",
  accept_terms: "r-terms", company_name: "r-company", non_field_errors: "r-email",
};

const LATER: { title: string; text: string; icon: "brief" | "users" | "card" }[] = [
  { title: "Company basics", text: "Industry, company size and website will be available after Phase 1. Your company name (collected in Step 1) is already saved with your account.", icon: "brief" },
  { title: "What are you hiring for?", text: "Hiring categories, locations and timeline will be available after Phase 1.", icon: "users" },
  { title: "Contact & about", text: "Headquarters city, work phone, receipts email and company summary will be available after Phase 1.", icon: "card" },
];

export default function EmployerRegister() {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({ full_name: "", email: "", password: "", password2: "", accept_terms: false, company_name: "" });
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [summary, setSummary] = useState<SummaryItem[]>([]);
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  function validate(): Record<string, string> {
    const e: Record<string, string> = {};
    if (!form.full_name.trim()) e.full_name = "Enter your full name";
    if (!form.email.trim()) e.email = "Enter your work email";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) e.email = "Enter a valid email address";
    if (!form.password) e.password = "Enter a password";
    else if (form.password.length < 8) e.password = "Password must be at least 8 characters";
    if (!form.password2) e.password2 = "Confirm your password";
    else if (form.password && form.password2 !== form.password) e.password2 = "Passwords do not match";
    if (!form.company_name.trim()) e.company_name = "Enter your company name";
    if (!form.accept_terms) e.accept_terms = "Accept the Terms and Privacy Policy to continue";
    return e;
  }

  function showErrors(e: Record<string, string>) {
    setErrs(e);
    setSummary(Object.entries(e).map(([k, v]) => ({ label: v, fieldId: IDMAP[k] })));
  }

  async function submitAccount(ev?: FormEvent) {
    ev?.preventDefault();
    setInfo("");
    const client = validate();
    if (Object.keys(client).length) { showErrors(client); return; }
    setErrs({}); setSummary([]); setLoading(true);
    try {
      await ensureCsrf();
      const res = await api<{ error?: { code?: string }; user?: unknown }>("/auth/register/employer", {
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
          items.push({ label: v, fieldId: IDMAP[key] });
        }
        setErrs(e); setSummary(items);
      } else if (err instanceof ApiError) {
        setSummary([{ label: err.message }]);
      } else {
        setSummary([{ label: "We couldn't create your account. Please try again." }]);
      }
    } finally { setLoading(false); }
  }

  const isDone = step === STEPS.length - 1;
  const later = LATER[step - 1];

  return (
    <WizardShell
      sideTitle="Set up hiring in five steps"
      sideFoot="Set up in minutes · Pay only for profiles you unlock"
      steps={STEPS}
      step={step}
      totalLabel={5}
      title="Employer registration"
      footNote="Candidate contact & CVs are never shown in previews — they unlock only after a verified purchase."
      hideFooter={isDone}
      onBack={step > 0 ? () => setStep((s) => s - 1) : null}
      onSkip={step >= 1 && step <= 3 ? () => setStep((s) => s + 1) : null}
      onNext={step === 0 ? () => void submitAccount() : step >= 1 && step <= 3 ? () => setStep((s) => s + 1) : undefined}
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
            <h3 style={{ marginBottom: 4 }}>Create your employer account</h3>
            <div className="frow">
              <Field id="r-cname" label="Your full name" required error={errs.full_name}>
                <Input id="r-cname" autoComplete="name" placeholder="Your full name" value={form.full_name} onChange={set("full_name")} invalid={!!errs.full_name} aria-describedby={errs.full_name ? "err-r-cname" : undefined} />
              </Field>
              <Field id="r-email" label="Work email" required error={errs.email}>
                <Input id="r-email" type="email" autoComplete="email" placeholder="you@company.com" value={form.email} onChange={set("email")} invalid={!!errs.email} aria-describedby={errs.email ? "err-r-email" : undefined} />
              </Field>
            </div>
            <div className="frow">
              <Field id="r-pass" label="Password" required error={errs.password}>
                <Input id="r-pass" type="password" autoComplete="new-password" placeholder="8+ characters" value={form.password} onChange={set("password")} invalid={!!errs.password} aria-describedby={errs.password ? "err-r-pass" : undefined} />
              </Field>
              <Field id="r-pass2" label="Confirm password" required error={errs.password2}>
                <Input id="r-pass2" type="password" autoComplete="new-password" placeholder="Repeat it" value={form.password2} onChange={set("password2")} invalid={!!errs.password2} aria-describedby={errs.password2 ? "err-r-pass2" : undefined} />
              </Field>
            </div>
            {/* Deviation: company_name is a required API field, so it is collected
                in Step 1 (Account) with the prototype's Company basics label/styling. */}
            <Field id="r-company" label="Company name" required error={errs.company_name}>
              <Input id="r-company" autoComplete="organization" placeholder="Company name" value={form.company_name} onChange={set("company_name")} invalid={!!errs.company_name} aria-describedby={errs.company_name ? "err-r-company" : undefined} />
            </Field>
            <Checkbox id="r-terms" checked={form.accept_terms} onChange={set("accept_terms")} invalid={!!errs.accept_terms} describedById={errs.accept_terms ? "err-r-terms" : undefined}>
              I agree to the <Link to="/terms">Terms</Link> and <Link to="/privacy">Privacy Policy</Link>. <span className="req">*</span>
            </Checkbox>
            {errs.accept_terms && <p className="err" id="err-r-terms" role="alert"><Icon name="alert" size="sm" /> <span>{errs.accept_terms}</span></p>}
          </section>
        </form>
      )}

      {later && step >= 1 && step <= 3 && (
        <section className="reg-step">
          <div className="spread"><h3>{later.title}</h3><Badge variant="warn">Skipped — do later</Badge></div>
          <div style={{ marginTop: 14 }}>
            <Lockbox icon={later.icon} title="Available in a later phase">
              <p className="small" style={{ marginTop: 6 }}>{later.text} Use “Do this later” or “Continue” — skipping never blocks you from logging in.</p>
            </Lockbox>
          </div>
        </section>
      )}

      {isDone && (
        <section className="reg-step">
          <h3 style={{ marginBottom: 4 }}>You're in — account active.</h3>
          <div className="stack small" style={{ gap: 10, marginBottom: 18, marginTop: 12 }}>
            <div className="spread"><span><Icon name="check" size="sm" style={{ verticalAlign: -3, color: "var(--success-d)" }} /> Account created — ready to use</span><Badge variant="ok" dot>Active</Badge></div>
            <div className="spread"><span>Company basics (step 2)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Hiring profile (step 3)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Contact &amp; about (step 4)</span><Badge variant="warn">Skipped — do later</Badge></div>
          </div>
          <Alert variant="info" icon="lock" style={{ marginBottom: 18 }}>
            <b>Previews never show contact details or CVs.</b> Those become available only after purchase.
          </Alert>
          <div className="row">
            <Button variant="pri" href="/login">Log in</Button>
            <Button variant="sec" href="/">Back to home</Button>
          </div>
          <p className="small" style={{ marginTop: 14 }}>Company details later? Log in any time — incomplete steps never block access to your account.</p>
        </section>
      )}
    </WizardShell>
  );
}

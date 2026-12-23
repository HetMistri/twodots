import { useState, type FormEvent } from "react";
import WizardShell from "../layouts/WizardShell";
import { Alert, Badge, ErrorSummary, Lockbox, type SummaryItem } from "../components/ui/feedback";
import { Button, Checkbox, Field, Input } from "../components/ui/controls";
import Icon from "../components/ui/Icon";
import { ApiError, api, ensureCsrf } from "../api";
import { Link, navigate } from "../router";

const STEPS = [
  { label: "Account" },
  { label: "Professional basics" },
  { label: "Skills & experience" },
  { label: "Your CV" },
  { label: "Preferences" },
  { label: "Done" },
];

const IDMAP: Record<string, string> = {
  full_name: "e-name", email: "e-email", password: "e-pass", password2: "e-pass2", accept_terms: "e-terms",
  non_field_errors: "e-name",
};

const LATER: { title: string; text: string; icon: "file" | "tag" | "up" | "set" }[] = [
  { title: "Professional basics", text: "Headline, location and a short summary will be available after Phase 1. Nothing here is collected during signup.", icon: "file" },
  { title: "Skills & experience", text: "Skills, experience and education will be available after Phase 1. Nothing here is collected during signup.", icon: "tag" },
  { title: "Your CV", text: "CV upload with ML-assisted extraction arrives in a later phase. No file is accepted during Phase 1 signup.", icon: "up" },
  { title: "Preferences", text: "Visibility and job-seeking preferences will be available after Phase 1.", icon: "set" },
];

export default function EmployeeRegister() {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({ full_name: "", email: "", password: "", password2: "", accept_terms: false });
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [summary, setSummary] = useState<SummaryItem[]>([]);
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  function validate(): Record<string, string> {
    const e: Record<string, string> = {};
    if (!form.full_name.trim()) e.full_name = "Enter your full name";
    if (!form.email.trim()) e.email = "Enter your email address";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) e.email = "Enter a valid email address";
    if (!form.password) e.password = "Enter a password";
    else if (form.password.length < 8) e.password = "Password must be at least 8 characters";
    if (!form.password2) e.password2 = "Confirm your password";
    else if (form.password && form.password2 !== form.password) e.password2 = "Passwords do not match";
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
      const res = await api<{ error?: { code?: string }; user?: unknown }>("/auth/register/employee", {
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
      sideTitle="Build your profile as you sign up"
      sideFoot="Free for employees · Nothing goes live until you confirm it · Contact & CV stay purchase-locked"
      steps={STEPS}
      step={step}
      totalLabel={5}
      title="Employee registration"
      footNote="We process your CV only for extraction & categorisation. Suggestions are never applied or priced until you confirm them."
      hideFooter={isDone}
      onBack={step > 0 ? () => setStep((s) => s - 1) : null}
      onSkip={step >= 1 && step <= 4 ? () => setStep((s) => s + 1) : null}
      onNext={step === 0 ? () => void submitAccount() : step >= 1 && step <= 4 ? () => setStep((s) => s + 1) : undefined}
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
            <h3 style={{ marginBottom: 4 }}>Create your employee account</h3>
            <div className="frow">
              <Field id="e-name" label="Full name" required error={errs.full_name}>
                <Input id="e-name" autoComplete="name" placeholder="Your full name" value={form.full_name} onChange={set("full_name")} invalid={!!errs.full_name} aria-describedby={errs.full_name ? "err-e-name" : undefined} />
              </Field>
              <Field id="e-email" label="Email address" required error={errs.email}>
                <Input id="e-email" type="email" autoComplete="email" placeholder="you@example.com" value={form.email} onChange={set("email")} invalid={!!errs.email} aria-describedby={errs.email ? "err-e-email" : undefined} />
              </Field>
            </div>
            <div className="frow">
              <Field id="e-pass" label="Password" required error={errs.password}>
                <Input id="e-pass" type="password" autoComplete="new-password" placeholder="8+ characters" value={form.password} onChange={set("password")} invalid={!!errs.password} aria-describedby={errs.password ? "err-e-pass" : undefined} />
              </Field>
              <Field id="e-pass2" label="Confirm password" required error={errs.password2}>
                <Input id="e-pass2" type="password" autoComplete="new-password" placeholder="Repeat it" value={form.password2} onChange={set("password2")} invalid={!!errs.password2} aria-describedby={errs.password2 ? "err-e-pass2" : undefined} />
              </Field>
            </div>
            <Checkbox id="e-terms" checked={form.accept_terms} onChange={set("accept_terms")} invalid={!!errs.accept_terms} describedById={errs.accept_terms ? "err-e-terms" : undefined}>
              I agree to the <Link to="/terms">Terms</Link> and <Link to="/privacy">Privacy Policy</Link>, including CV processing for extraction &amp; categorisation. <span className="req">*</span>
            </Checkbox>
            {errs.accept_terms && <p className="err" id="err-e-terms" role="alert"><Icon name="alert" size="sm" /> <span>{errs.accept_terms}</span></p>}
          </section>
        </form>
      )}

      {later && step >= 1 && step <= 4 && (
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
          <h3 style={{ marginBottom: 4 }}>You're in.</h3>
          <div className="stack small" style={{ gap: 10, marginBottom: 18, marginTop: 12 }}>
            <div className="spread"><span><Icon name="check" size="sm" style={{ verticalAlign: -3, color: "var(--success-d)" }} /> Account created</span><Badge variant="ok" dot>Active</Badge></div>
            <div className="spread"><span>Professional basics (step 2)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Skills &amp; experience (step 3)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Your CV (step 4)</span><Badge variant="warn">Skipped — do later</Badge></div>
            <div className="spread"><span>Preferences (step 5)</span><Badge variant="warn">Skipped — do later</Badge></div>
          </div>
          <Alert variant="info" icon="eye" style={{ marginBottom: 18 }}>
            <b>Complete your profile later</b> — employers can only find you after you confirm your details. CV upload and review arrive in a later phase.
          </Alert>
          <div className="row">
            <Button variant="pri" href="/login">Log in</Button>
            <Button variant="sec" href="/">Back to home</Button>
          </div>
          <p className="small" style={{ marginTop: 14 }}>Prefer later? Log in any time — incomplete steps never block access to your account.</p>
        </section>
      )}
    </WizardShell>
  );
}

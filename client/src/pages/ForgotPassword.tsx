import { useState, type FormEvent } from "react";
import AuthSplit from "../layouts/AuthSplit";
import { Card, ErrorSummary, type SummaryItem } from "../components/ui/feedback";
import { Button, Field, Input } from "../components/ui/controls";
import { navigate } from "../router";
import { ApiError, api, ensureCsrf } from "../api";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [summary, setSummary] = useState<SummaryItem[]>([]);
  const [loading, setLoading] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setErrs({}); setSummary([]);
    if (!email.trim()) {
      setErrs({ email: "Enter your email address" });
      setSummary([{ label: "Enter your email address", fieldId: "fp-email" }]);
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setErrs({ email: "Enter a valid email address" });
      setSummary([{ label: "Enter a valid email address", fieldId: "fp-email" }]);
      return;
    }
    setLoading(true);
    try {
      await ensureCsrf();
      await api("/auth/password-reset/request", { method: "POST", body: JSON.stringify({ email: email.trim() }) });
      // The backend always returns 200 (anti-enumeration); the reset page
      // handles a missing/unknown email gracefully. Navigate on success.
      navigate(`/reset-password?email=${encodeURIComponent(email.trim())}`);
    } catch (err) {
      if (err instanceof ApiError && Object.keys(err.fields).length) {
        const fe: Record<string, string> = {};
        const items: SummaryItem[] = [];
        for (const [k, v] of Object.entries(err.fields)) { fe[k] = v; items.push({ label: v, fieldId: k === "email" ? "fp-email" : undefined }); }
        setErrs(fe); setSummary(items);
      } else if (err instanceof ApiError) {
        setSummary([{ label: err.message }]);
      } else {
        setSummary([{ label: "We couldn't send the reset link. Please try again." }]);
      }
    } finally { setLoading(false); }
  }

  return (
    <AuthSplit
      sideTitle="Reset your password securely"
      sideIntro="We'll email a single-use, expiring link. If the account exists, you'll always see the same confirmation."
      features={[
        { icon: "check", text: "Links expire and can be used once." },
        { icon: "check", text: "Resetting revokes your other sessions." },
        { icon: "check", text: "Your password is stored hashed — never in plain text." },
      ]}
    >
      <Card>
        <h3>Forgot your password?</h3>
        <p className="small mut" style={{ margin: "6px 0 14px" }}>
          We'll email a single-use, expiring reset link. If the account exists, you'll always see the same confirmation.
        </p>
        <ErrorSummary items={summary} />
        <form onSubmit={submit} noValidate>
          {/* Deviation: prototype used an aria-label-only input; a visible label is
              rendered to meet the accessibility contract, layout kept. */}
          <Field id="fp-email" label="Email address" required error={errs.email}>
            <Input id="fp-email" type="email" autoComplete="email" placeholder="Email address" value={email} onChange={(e) => setEmail(e.target.value)} invalid={!!errs.email} aria-describedby={errs.email ? "err-fp-email" : undefined} />
          </Field>
          <Button variant="sec" type="submit" disabled={loading} wide>{loading ? "Sending…" : "Send reset link"}</Button>
        </form>
      </Card>
    </AuthSplit>
  );
}

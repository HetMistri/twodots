import { useState, type FormEvent } from "react";
import AuthSplit from "../layouts/AuthSplit";
import { Alert, Card, ErrorSummary, type SummaryItem } from "../components/ui/feedback";
import { Button, Field, Input } from "../components/ui/controls";
import Icon from "../components/ui/Icon";
import { ApiError, api, ensureCsrf } from "../api";
import { Link } from "../router";

export default function ResetPassword() {
  const params = new URLSearchParams(window.location.search);
  const uid = params.get("uid") || "";
  const token = params.get("token") || "";
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [summary, setSummary] = useState<SummaryItem[]>([]);
  const [done, setDone] = useState(false);
  const [loading, setLoading] = useState(false);
  const linkInvalid = !uid || !token;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setErrs({}); setSummary([]);
    const ce: Record<string, string> = {};
    if (!password) ce.password = "Enter a new password";
    else if (password.length < 8) ce.password = "Password must be at least 8 characters";
    if (!password2) ce.password2 = "Confirm your new password";
    else if (password && password2 !== password) ce.password2 = "Passwords do not match";
    if (Object.keys(ce).length) {
      setErrs(ce);
      setSummary(Object.entries(ce).map(([k, v]) => ({ label: v, fieldId: k === "password" ? "rp-pass" : "rp-pass2" })));
      return;
    }
    setLoading(true);
    try {
      await ensureCsrf();
      await api("/auth/password-reset/confirm", { method: "POST", body: JSON.stringify({ uid, token, password, password2 }) });
      setDone(true);
    } catch (err) {
      if (err instanceof ApiError) {
        if (Object.keys(err.fields).length) {
          const fe: Record<string, string> = {};
          const items: SummaryItem[] = [];
          for (const [k, v] of Object.entries(err.fields)) {
            fe[k] = v;
            items.push({ label: v, fieldId: k === "password" ? "rp-pass" : k === "password2" ? "rp-pass2" : undefined });
          }
          setErrs(fe); setSummary(items);
        } else {
          // Invalid/expired token etc: backend message, summary only.
          setSummary([{ label: err.message }]);
        }
      } else {
        setSummary([{ label: "We couldn't update your password. Please try again." }]);
      }
    } finally { setLoading(false); }
  }

  return (
    <AuthSplit
      sideTitle="Set a new password"
      backTo="/login"
      backLabel="← Back to log in"
      features={[
        { icon: "check", text: "Your other sessions are signed out when you reset." },
        { icon: "check", text: "Passwords managers and paste are always allowed." },
        { icon: "check", text: "Expired link? Request a fresh one from the forgot-password page." },
      ]}
    >
      <Card>
        <ErrorSummary items={summary} />
        {linkInvalid && !done && (
          <div style={{ marginBottom: 16 }}>
            <Alert variant="err" icon="alert">
              <b>This reset link is invalid.</b> Request a fresh one from the <Link to="/forgot-password">forgot-password page</Link>.
            </Alert>
          </div>
        )}
        {!done ? (
          <div>
            <h2 style={{ fontSize: 24 }}>Choose a new password</h2>
            <form onSubmit={submit} noValidate style={{ marginTop: 16 }}>
              <Field id="rp-pass" label="New password" required error={errs.password}>
                <Input id="rp-pass" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} invalid={!!errs.password} aria-describedby={errs.password ? "err-rp-pass" : undefined} />
              </Field>
              <Field id="rp-pass2" label="Confirm new password" required error={errs.password2}>
                <Input id="rp-pass2" type="password" autoComplete="new-password" value={password2} onChange={(e) => setPassword2(e.target.value)} invalid={!!errs.password2} aria-describedby={errs.password2 ? "err-rp-pass2" : undefined} />
              </Field>
              <Button variant="pri" wide type="submit" disabled={loading || linkInvalid}>{loading ? "Updating…" : "Update password"}</Button>
            </form>
          </div>
        ) : (
          <div style={{ textAlign: "center", padding: "12px 0 4px" }}>
            <div style={{ width: 60, height: 60, borderRadius: "50%", background: "var(--success-bg)", color: "var(--success-d)", display: "grid", placeItems: "center", margin: "0 auto 14px" }}>
              <Icon name="check" size="lg" />
            </div>
            <h3>Password updated</h3>
            <p className="small mut" style={{ margin: "8px 0 16px" }}>You can now log in with your new password.</p>
            <Button variant="pri" href="/login">Log in</Button>
          </div>
        )}
      </Card>
    </AuthSplit>
  );
}

import { useState, type FormEvent } from "react";
import AuthSplit from "../layouts/AuthSplit";
import { Card, ErrorSummary, Alert, type SummaryItem } from "../components/ui/feedback";
import { Button, Field, Input } from "../components/ui/controls";
import Icon from "../components/ui/Icon";
import { ApiError } from "../api";
import { useAuth, postLoginNavigate } from "../auth";
import { Link } from "../router";

export default function Login() {
  const { login, signedOut } = useAuth();
  const params = new URLSearchParams(window.location.search);
  const loggedOut = params.get("logged_out") === "1";
  const expired = params.get("expired") === "1";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [summary, setSummary] = useState<SummaryItem[]>([]);
  const [fieldErrs, setFieldErrs] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setSummary([]); setFieldErrs({});
    const client: Record<string, string> = {};
    if (!email.trim()) client.email = "Enter your email address";
    if (!password) client.password = "Enter your password";
    if (Object.keys(client).length) {
      setFieldErrs(client);
      setSummary(Object.entries(client).map(([k, v]) => ({ label: v, fieldId: k === "email" ? "login-email" : "login-pass" })));
      return;
    }
    setLoading(true);
    try {
      const user = await login(email.trim(), password);
      postLoginNavigate(user);
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.code === "E201" || err.status === 401) {
          // E201: summary only, no field marked invalid, values preserved.
          setSummary([{ label: "Email or password is incorrect" }]);
        } else if (Object.keys(err.fields).length) {
          const map: Record<string, string> = {};
          const items: SummaryItem[] = [];
          for (const [k, v] of Object.entries(err.fields)) {
            map[k] = v;
            items.push({ label: v, fieldId: k === "email" ? "login-email" : k === "password" ? "login-pass" : undefined });
          }
          setFieldErrs(map);
          setSummary(items);
        } else {
          setSummary([{ label: err.message }]);
        }
      } else {
        setSummary([{ label: "We couldn't sign you in. Please try again." }]);
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthSplit
      sideTitle="Welcome back to Twodots"
      sideIntro="Your candidates, purchases and CVs — exactly where you left them."
      features={[
        { icon: "check", text: "Purchased profiles stay in your account." },
        { icon: "check", text: "Every CV download is logged with its exact version." },
        { icon: "check", text: "Prices confirmed at checkout, never guessed in the browser." },
      ]}
    >
      <Card>
        <div className="spread">
          <div><h2 style={{ fontSize: 24 }}>Welcome back</h2></div>
          <Icon name="key" size="lg" style={{ color: "var(--brand-600)" }} />
        </div>
        {(loggedOut || signedOut) ? (
          <Alert variant="info" icon="check" title="You've been signed out." style={{ margin: "14px 0 16px" }}>
            You can sign in again whenever you're ready.
          </Alert>
        ) : expired && (
          <Alert variant="info" icon="lock" title="Your session expired." style={{ margin: "14px 0 16px" }}>
            Log in again to continue — you will return to where you were. Only work saved on the server is kept.
          </Alert>
        )}
        <div style={{ marginTop: 16 }}>
          <ErrorSummary items={summary} />
        </div>
        <form onSubmit={submit} noValidate>
          <Field id="login-email" label="Email address" required error={fieldErrs.email}>
            <Input id="login-email" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} invalid={!!fieldErrs.email} aria-describedby={fieldErrs.email ? "err-login-email" : undefined} />
          </Field>
          <Field id="login-pass" label="Password" required error={fieldErrs.password}>
            <Input id="login-pass" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} invalid={!!fieldErrs.password} aria-describedby={fieldErrs.password ? "err-login-pass" : undefined} />
          </Field>
          <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 16 }}>
            <Link to="/forgot-password" className="small" style={{ fontWeight: 600 }}>Forgot password?</Link>
          </div>
          <Button variant="pri" wide type="submit" disabled={loading}>{loading ? "Signing in…" : "Log in securely"}</Button>
        </form>
        <div className="div" />
        <p className="small" style={{ textAlign: "center" }}>New to Twodots? <Link to="/register" style={{ fontWeight: 700 }}>Create an account</Link></p>
      </Card>
    </AuthSplit>
  );
}

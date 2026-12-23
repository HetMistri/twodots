import { useState, type FormEvent } from "react";
import AuthSplit from "../layouts/AuthSplit";
import { Alert, Card, ErrorSummary, type SummaryItem } from "../components/ui/feedback";
import Icon from "../components/ui/Icon";
import { Button, Field, Input } from "../components/ui/controls";
import { Link } from "../router";
import { ApiError, api, ensureCsrf } from "../api";

type FormStatus = "idle" | "submitting" | "success" | "error";

const FIELD_IDS: Record<string, string> = { otp: "rp-otp", password: "rp-pass", password2: "rp-pass2", email: "rp-email" };

export default function ResetPassword() {
  const params = new URLSearchParams(window.location.search);
  const email = params.get("email") || "";
  const missingEmail = !email.trim();

  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [status, setStatus] = useState<FormStatus>("idle");
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [summary, setSummary] = useState<SummaryItem[]>([]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setErrs({}); setSummary([]);
    const ce: Record<string, string> = {};
    if (missingEmail) ce.email = "Email address is missing from the link.";
    if (!otp) ce.otp = "Enter the 6-digit verification code.";
    else if (!/^[0-9]{6}$/.test(otp)) ce.otp = "Enter a valid 6-digit code.";
    if (!password) ce.password = "Enter a new password";
    else if (password.length < 8) ce.password = "Password must be at least 8 characters";
    if (!password2) ce.password2 = "Confirm your new password";
    else if (password && password2 !== password) ce.password2 = "Passwords do not match";
    if (Object.keys(ce).length) {
      setErrs(ce);
      setSummary(Object.entries(ce).map(([k, v]) => ({ label: v, fieldId: FIELD_IDS[k] })));
      setStatus("error");
      return;
    }
    setStatus("submitting");
    try {
      await ensureCsrf();
      await api("/auth/password-reset/confirm", {
        method: "POST",
        body: JSON.stringify({ email: email.trim(), otp, password, password2 }),
      });
      setStatus("success");
    } catch (err) {
      setStatus("error");
      if (err instanceof ApiError) {
        if (Object.keys(err.fields).length) {
          const items: SummaryItem[] = [];
          for (const [k, v] of Object.entries(err.fields)) {
            items.push({ label: v, fieldId: FIELD_IDS[k] });
          }
          setSummary(items);
        } else {
          setSummary([{ label: err.message }]);
        }
      } else {
        setSummary([{ label: "We couldn't reset your password. Please check your connection and try again." }]);
      }
    }
  }

  return (
    <AuthSplit
      sideTitle="Set a new password"
      backTo="/login"
      backLabel="← Back to log in"
      features={[
        { icon: "check", text: "Your other sessions are signed out when you reset." },
        { icon: "check", text: "Password managers and paste are always allowed." },
        { icon: "check", text: "Expired code? Request a fresh one from the forgot-password page." },
      ]}
    >
      <Card>
        {missingEmail && (
          <Alert variant="err" icon="alert" style={{ marginBottom: 14 }}>
            <b>Email address missing.</b> Start from the <Link to="/forgot-password">forgot-password page</Link> to request a reset code.
          </Alert>
        )}
        {!missingEmail && status !== "success" && (
          <>
            <h2 style={{ fontSize: 24 }}>Reset your password</h2>
            <p className="small mut" style={{ margin: "6px 0 14px" }}>
              Enter the 6-digit code sent to <b>{email}</b> and choose a new password.
            </p>
            <ErrorSummary items={summary} />
            <form onSubmit={submit} noValidate style={{ marginTop: 16 }}>
              <Field id="rp-otp" label="Verification code" required error={errs.otp}>
                <Input
                  id="rp-otp"
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  pattern="[0-9]*"
                  autoComplete="one-time-code"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value.replace(/[^0-9]/g, ""))}
                  invalid={!!errs.otp}
                  aria-describedby={errs.otp ? "err-rp-otp" : undefined}
                />
              </Field>
              <Field id="rp-pass" label="New password" required error={errs.password}>
                <Input id="rp-pass" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} invalid={!!errs.password} aria-describedby={errs.password ? "err-rp-pass" : undefined} />
              </Field>
              <Field id="rp-pass2" label="Confirm new password" required error={errs.password2}>
                <Input id="rp-pass2" type="password" autoComplete="new-password" value={password2} onChange={(e) => setPassword2(e.target.value)} invalid={!!errs.password2} aria-describedby={errs.password2 ? "err-rp-pass2" : undefined} />
              </Field>
              <Button variant="pri" wide type="submit" disabled={status === "submitting"}>{status === "submitting" ? "Resetting…" : "Reset password"}</Button>
            </form>
          </>
        )}
        {!missingEmail && status === "success" && (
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

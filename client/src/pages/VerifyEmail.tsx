import { useEffect, useState, type FormEvent } from "react";
import AuthSplit from "../layouts/AuthSplit";
import { Alert, Card, ErrorSummary, type SummaryItem } from "../components/ui/feedback";
import Icon from "../components/ui/Icon";
import { Button, Field, Input } from "../components/ui/controls";
import { ApiError, api, ensureCsrf } from "../api";

const RESEND_COOLDOWN_SECONDS = 30;

type FormStatus = "idle" | "dirty" | "submitting" | "error" | "success";

const FIELD_IDS: Record<string, string> = { otp: "ve-otp" };

export default function VerifyEmail() {
  const params = new URLSearchParams(window.location.search);
  const email = params.get("email") || "";
  const missingEmail = !email.trim();

  const [status, setStatus] = useState<FormStatus>("idle");
  const [otp, setOtp] = useState("");
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [summary, setSummary] = useState<SummaryItem[]>([]);
  const [resendOk, setResendOk] = useState(false);
  const [resendRemaining, setResendRemaining] = useState(0);
  const cooldownActive = resendRemaining > 0;

  useEffect(() => {
    if (!cooldownActive) return;
    const id = setInterval(() => {
      setResendRemaining((r) => (r <= 1 ? 0 : r - 1));
    }, 1000);
    return () => clearInterval(id);
  }, [cooldownActive]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setResendOk(false);
    setErrs({}); setSummary([]);
    const ce: Record<string, string> = {};
    if (!otp) ce.otp = "Enter the 6-digit verification code.";
    else if (!/^[0-9]{6}$/.test(otp)) ce.otp = "Enter a valid 6-digit code.";
    if (Object.keys(ce).length) {
      setErrs(ce);
      setSummary(Object.entries(ce).map(([k, v]) => ({ label: v, fieldId: FIELD_IDS[k] })));
      setStatus("error");
      return;
    }
    setStatus("submitting");
    try {
      await ensureCsrf();
      await api("/auth/otp/verify", {
        method: "POST",
        body: JSON.stringify({ email: email.trim(), otp, purpose: "email-verify" }),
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
        setSummary([{ label: "We couldn't verify your email. Please check your connection and try again." }]);
      }
    }
  }

  async function resend() {
    if (resendRemaining > 0 || status === "submitting" || missingEmail) return;
    setResendOk(false); setErrs({}); setSummary([]);
    try {
      await ensureCsrf();
      await api("/auth/password-reset/request", {
        method: "POST",
        body: JSON.stringify({ email: email.trim() }),
      });
      setResendOk(true);
      setResendRemaining(RESEND_COOLDOWN_SECONDS);
    } catch {
      setSummary([{ label: "We couldn't resend the code. Please try again." }]);
      setStatus("error");
    }
  }

  const verifyDisabled = status === "submitting" || missingEmail || !otp;
  const resendDisabled = cooldownActive || status === "submitting" || missingEmail;

  return (
    <AuthSplit
      sideTitle="Verify your email"
      sideIntro="A 6-digit code was sent to your email. Enter it below to activate your account."
      backTo="/login"
      backLabel="← Back to log in"
      features={[
        { icon: "check", text: "The code expires after a short time." },
        { icon: "check", text: "Didn't receive it? Request a new code." },
        { icon: "check", text: "Your account stays inactive until you verify it." },
      ]}
    >
      <Card>
        {missingEmail && (
          <Alert variant="err" icon="alert" style={{ marginBottom: 14 }}>
            <b>Email address missing.</b> Register again to start email verification.
          </Alert>
        )}
        {!missingEmail && status !== "success" && (
          <>
            <h2>Verify your email address</h2>
            <p className="small mut" style={{ margin: "6px 0 14px" }}>
              We sent a 6-digit code to <b>{email}</b>. Enter it below to activate your account.
            </p>
            <ErrorSummary items={summary} />
            <form onSubmit={submit} noValidate>
              <Field id="ve-otp" label="Verification code" required error={errs.otp}>
                <Input
                  id="ve-otp"
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  pattern="[0-9]*"
                  autoComplete="one-time-code"
                  value={otp}
                  onChange={(e) => {
                    setOtp(e.target.value.replace(/[^0-9]/g, ""));
                    if (status === "idle") setStatus("dirty");
                  }}
                  invalid={!!errs.otp}
                  aria-describedby={errs.otp ? "err-ve-otp" : undefined}
                />
              </Field>
              <div style={{ marginTop: 18, display: "flex", gap: 10, flexWrap: "wrap" }}>
                <Button variant="pri" type="submit" disabled={verifyDisabled}>
                  {status === "submitting" ? "Verifying…" : "Verify email"}
                </Button>
                <Button variant="ghost" onClick={resend} disabled={resendDisabled}>
                  {resendRemaining > 0 ? `Resend code in ${resendRemaining}s` : "Didn't receive it? Resend code"}
                </Button>
              </div>
              {resendOk && (
                <Alert variant="ok" icon="check" style={{ marginTop: 10 }}>
                  A new code has been sent to your email.
                </Alert>
              )}
            </form>
          </>
        )}
        {!missingEmail && status === "success" && (
          <div style={{ textAlign: "center", padding: "12px 0 4px" }}>
            <div style={{ width: 60, height: 60, borderRadius: "50%", background: "var(--success-bg)", color: "var(--success-d)", display: "grid", placeItems: "center", margin: "0 auto 14px" }}>
              <Icon name="check" size="lg" />
            </div>
            <h3>Email verified</h3>
            <p className="small mut" style={{ margin: "8px 0 16px" }}>
              Your account is now active. Log in with your email and password.
            </p>
            <Button variant="pri" href="/login">Log in</Button>
          </div>
        )}
      </Card>
    </AuthSplit>
  );
}

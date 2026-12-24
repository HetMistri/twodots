import { useEffect, useId, useRef, useState } from "react";
import { Alert, ErrorSummary } from "../ui/feedback";
import { Button, Field, Textarea, describedBy } from "../ui/controls";
import OtpInput from "../common/OtpInput";
import { api, ensureCsrf, ApiError } from "../../api";

type Step = "confirm" | "verify" | "done";
type Action = "send" | "resend" | "verify" | null;

function useDeleteDialogFocus(open: boolean, busy: boolean, onClose: () => void) {
  const panelRef = useRef<HTMLDivElement>(null);
  const labelId = useId();
  const busyRef = useRef(busy);
  const closeRef = useRef(onClose);

  useEffect(() => {
    busyRef.current = busy;
    closeRef.current = onClose;
  }, [busy, onClose]);

  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const panel = panelRef.current;

    const focusables = () => {
      if (!panel) return [] as HTMLElement[];
      return Array.from(
        panel.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      ).filter((el) => !el.hasAttribute("hidden"));
    };

    const first = focusables()[0];
    (first ?? panel)?.focus();

    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        if (!busyRef.current) {
          event.preventDefault();
          closeRef.current();
        }
        return;
      }
      if (event.key !== "Tab") return;
      const items = focusables();
      if (items.length === 0) {
        event.preventDefault();
        panel?.focus();
        return;
      }
      const firstEl = items[0];
      const lastEl = items[items.length - 1];
      const active = document.activeElement;
      if (event.shiftKey) {
        if (active === firstEl || !panel?.contains(active)) {
          event.preventDefault();
          lastEl.focus();
        }
      } else if (active === lastEl || !panel?.contains(active)) {
        event.preventDefault();
        firstEl.focus();
      }
    }

    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      if (previous && document.contains(previous)) previous.focus();
    };
  }, [open]);

  return { panelRef, labelId };
}

export default function DeleteAccountDialog({
  open,
  email,
  onClose,
  onScheduled,
}: {
  open: boolean;
  email: string;
  onClose: () => void;
  onScheduled: () => void;
}) {
  const [step, setStep] = useState<Step>("confirm");
  const [reason, setReason] = useState("");
  const [otp, setOtp] = useState("");
  const [summary, setSummary] = useState<{ label: string; fieldId?: string }[]>([]);
  const [fieldErrs, setFieldErrs] = useState<Record<string, string>>({});
  const [action, setAction] = useState<Action>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const busy = action !== null;
  const { panelRef, labelId } = useDeleteDialogFocus(open, busy, onClose);

  // Reset the flow on open/close so reopening always starts at step one.
  useEffect(() => {
    /* eslint-disable react/set-state-in-effect */
    setStep("confirm");
    setReason("");
    setOtp("");
    setSummary([]);
    setFieldErrs({});
    setAction(null);
    setNotice(null);
    /* eslint-enable react/set-state-in-effect */
  }, [open]);

  async function sendRequest(kind: "send" | "resend") {
    setSummary([]);
    setFieldErrs({});
    setNotice(null);
    setAction(kind);
    try {
      await ensureCsrf();
      await api("/auth/me/deletion-request", {
        method: "POST",
        body: JSON.stringify({ reason: reason.trim() }),
      });
      if (kind === "send") {
        setStep("verify");
        setOtp("");
      } else {
        setNotice("A new verification code has been sent to your email.");
      }
    } catch (err) {
      if (err instanceof ApiError) {
        if (Object.keys(err.fields).length) {
          setFieldErrs(err.fields);
          setSummary(Object.entries(err.fields).map(([key, message]) => ({
            label: message,
            fieldId: key === "reason" ? "dad-reason" : undefined,
          })));
        } else {
          setSummary([{ label: err.message }]);
        }
      } else {
        setSummary([{ label: "Couldn't send the verification code. Please try again." }]);
      }
    } finally {
      setAction(null);
    }
  }

  async function verifyOtp() {
    setSummary([]);
    setFieldErrs({});
    setNotice(null);

    if (!/^\d{6}$/.test(otp)) {
      setFieldErrs({ otp: "Enter the 6-digit code from your email." });
      setSummary([{ label: "Enter the 6-digit code from your email.", fieldId: "dad-otp" }]);
      return;
    }

    setAction("verify");
    try {
      await ensureCsrf();
      await api("/auth/otp/verify", {
        method: "POST",
        body: JSON.stringify({ email, otp, purpose: "account_deletion" }),
      });
      setOtp("");
      setStep("done");
      onScheduled();
    } catch (err) {
      if (err instanceof ApiError) {
        if (Object.keys(err.fields).length) {
          const mappedErrs: Record<string, string> = {};
          const items: { label: string; fieldId?: string }[] = [];
          for (const [key, message] of Object.entries(err.fields)) {
            if (key === "otp" || key === "code") {
              mappedErrs.otp = message;
              items.push({ label: message, fieldId: "dad-otp" });
            } else {
              mappedErrs[key] = message;
              items.push({ label: message });
            }
          }
          setFieldErrs(mappedErrs);
          setSummary(items);
        } else {
          setSummary([{ label: err.message }]);
        }
      } else {
        setSummary([{ label: "Couldn't verify the code. Please try again." }]);
      }
    } finally {
      setAction(null);
    }
  }

  function backToConfirm() {
    setStep("confirm");
    setOtp("");
    setSummary([]);
    setFieldErrs({});
    setNotice(null);
  }

  if (!open) return null;

  return (
    <div
      className="modal-overlay"
      onClick={(event) => {
        if (event.target === event.currentTarget && !busy) onClose();
      }}
    >
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelId}
        ref={panelRef}
        tabIndex={-1}
      >
        {step === "confirm" && (
          <>
            <h3 id={labelId} className="modal-title">Delete account</h3>
            <div className="modal-body">
              <ErrorSummary items={summary} />
              <Alert variant="warn" icon="alert" style={{ marginBottom: 16 }}>
                Deletion is scheduled 31 days after OTP confirmation. Your account remains active until then,
                and you can cancel the deletion anytime before the scheduled date.
              </Alert>
              <Field id="dad-reason" label="Reason (optional)" hint="Tell us why you're leaving. Maximum 1000 characters." error={fieldErrs.reason}>
                <Textarea
                  id="dad-reason"
                  value={reason}
                  maxLength={1000}
                  onChange={(event) => {
                    setReason(event.target.value);
                    if (fieldErrs.reason) {
                      setFieldErrs((prev) => {
                        const next = { ...prev };
                        delete next.reason;
                        return next;
                      });
                    }
                  }}
                  invalid={!!fieldErrs.reason}
                  aria-describedby={describedBy("dad-reason", !!fieldErrs.reason, true)}
                />
              </Field>
            </div>
            <div className="modal-foot">
              <Button variant="sec" onClick={onClose} disabled={busy}>Cancel</Button>
              <Button
                variant="dng"
                onClick={() => void sendRequest("send")}
                disabled={busy}
                aria-busy={action === "send" || undefined}
              >
                {action === "send" ? "Sending…" : "Send verification code"}
              </Button>
            </div>
          </>
        )}

        {step === "verify" && (
          <>
            <h3 id={labelId} className="modal-title">Verify your email</h3>
            <div className="modal-body">
              <ErrorSummary items={summary} />
              <Alert variant="info" icon="lock" style={{ marginBottom: 16 }}>
                A 6-digit verification code was sent to <b>{email}</b>. Enter it below to confirm account deletion.
              </Alert>
              {notice && (
                <Alert variant="ok" icon="check" style={{ marginBottom: 16 }}>{notice}</Alert>
              )}
              <Field id="dad-otp" label="Verification code" required error={fieldErrs.otp}>
                <OtpInput
                  id="dad-otp"
                  value={otp}
                  onChange={(value) => {
                    setOtp(value);
                    if (fieldErrs.otp) {
                      setFieldErrs((prev) => {
                        const next = { ...prev };
                        delete next.otp;
                        return next;
                      });
                    }
                  }}
                  invalid={!!fieldErrs.otp}
                  disabled={busy}
                  describedBy={describedBy("dad-otp", !!fieldErrs.otp, false)}
                  autoFocus
                  ariaLabel="6-digit verification code"
                />
              </Field>
            </div>
            <div className="modal-foot">
              <Button variant="sec" onClick={backToConfirm} disabled={busy}>Back</Button>
              <Button
                variant="ghost"
                onClick={() => void sendRequest("resend")}
                disabled={busy}
                aria-busy={action === "resend" || undefined}
              >
                {action === "resend" ? "Sending…" : "Resend code"}
              </Button>
              <Button variant="sec" onClick={onClose} disabled={busy}>Cancel</Button>
              <Button
                variant="dng"
                onClick={() => void verifyOtp()}
                disabled={busy}
                aria-busy={action === "verify" || undefined}
              >
                {action === "verify" ? "Verifying…" : "Verify and schedule deletion"}
              </Button>
            </div>
          </>
        )}

        {step === "done" && (
          <>
            <h3 id={labelId} className="modal-title">Account deletion scheduled</h3>
            <div className="modal-body">
              <Alert variant="ok" icon="check" style={{ marginBottom: 16 }}>
                Your account is scheduled for deletion 31 days after verification. It remains active until
                the scheduled date, and you can cancel the deletion anytime before then by signing in and
                visiting Settings.
              </Alert>
              <p className="small mut">A confirmation was sent to {email}.</p>
            </div>
            <div className="modal-foot">
              <Button variant="pri" onClick={onClose}>Close</Button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

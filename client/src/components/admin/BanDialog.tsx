import { useEffect, useState } from "react";
import ConfirmDialog from "../common/ConfirmDialog";
import { Alert } from "../ui/feedback";
import { Field, Textarea } from "../ui/controls";

export default function BanDialog({
  open,
  action,
  userName,
  busy = false,
  error = null,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  action: "ban" | "reactivate";
  userName: string;
  busy?: boolean;
  error?: string | null;
  onConfirm: (reason: string) => void;
  onCancel: () => void;
}) {
  const [reason, setReason] = useState("");
  const isBan = action === "ban";

  // Reset the local reason whenever the dialog opens or the action changes.
  useEffect(() => {
    // eslint-disable-next-line react/set-state-in-effect
    setReason("");
  }, [open, action]);

  return (
    <ConfirmDialog
      open={open}
      title={isBan ? "Ban user?" : "Reactivate user?"}
      confirmLabel={isBan ? "Ban user" : "Reactivate user"}
      variant={isBan ? "dng" : "pri"}
      busy={busy}
      onConfirm={() => onConfirm(isBan ? reason.trim() : "")}
      onCancel={onCancel}
    >
      {error && <Alert variant="err" icon="alert">{error}</Alert>}
      {isBan ? (
        <>
          <p className="small" style={{ marginBottom: 12 }}>
            <b>{userName}</b> will no longer be able to sign in. The account can be reactivated later.
          </p>
          <Field id="ban-reason" label="Reason (optional)" hint="Recorded in the audit log. Maximum 500 characters.">
            <Textarea
              id="ban-reason"
              value={reason}
              maxLength={500}
              onChange={(e) => setReason(e.target.value)}
              disabled={busy}
              aria-describedby="hint-ban-reason"
              placeholder="Why is this account being banned?"
            />
          </Field>
        </>
      ) : (
        <p className="small">
          <b>{userName}</b> will be able to sign in again immediately.
        </p>
      )}
    </ConfirmDialog>
  );
}

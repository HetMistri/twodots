import { useState } from "react";
import { confirmProfile } from "../../api/employee";
import { Card } from "../../components/ui/feedback";
import { Button } from "../../components/ui/controls";
import { navigate } from "../../router";

export default function ProfileConfirm() {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  async function confirm() {
    setBusy(true);
    try {
      await confirmProfile();
      setMsg("Confirmed");
      navigate("/app/employee", true);
    } catch (e: any) { setMsg(e.message); }
    finally { setBusy(false); }
  }
  return (
    <div className="p-6 space-y-4">
      <Card>
        <h2 className="text-lg font-semibold">Confirm profile</h2>
        <p className="text-sm">Finalize your profile from the extracted CV.</p>
        <div className="mt-3"><Button onClick={confirm} disabled={busy}>{busy ? "Confirming…" : "Confirm"}</Button></div>
        {msg && <p className="text-sm mt-2">{msg}</p>}
      </Card>
    </div>
  );
}
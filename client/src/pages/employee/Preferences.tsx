import { useEffect, useState } from "react";
import { getEmployeeProfile, patchEmployeeProfile, patchVisibility } from "../../api/employee";
import { Card } from "../../components/ui/feedback";
import { Button, Field, Select } from "../../components/ui/controls";

export default function Preferences() {
  const [jobStatus, setJobStatus] = useState("looking");
  const [visibility, setVisibility] = useState("public");
  const [busy, setBusy] = useState(false);
  useEffect(() => { getEmployeeProfile().then((p: any) => { if (p.job_status) setJobStatus(p.job_status); if (p.visibility) setVisibility(p.visibility); }); }, []);
  async function save() {
    setBusy(true);
    try {
      await patchEmployeeProfile({ job_status: jobStatus });
      await patchVisibility(visibility);
    } finally { setBusy(false); }
  }
  return (
    <div className="p-6 space-y-4">
      <Card>
        <h2 className="text-lg font-semibold">Preferences</h2>
        <Field id="job" label="Job status">
          <Select id="job" value={jobStatus} onChange={(e) => setJobStatus(e.target.value)}>
            <option value="looking">Looking</option>
            <option value="open_to_better">Open to better</option>
            <option value="not_looking">Not looking</option>
          </Select>
        </Field>
        <Field id="vis" label="Visibility">
          <Select id="vis" value={visibility} onChange={(e) => setVisibility(e.target.value)}>
            <option value="public">Public</option>
            <option value="private">Private</option>
          </Select>
        </Field>
        <div className="mt-3"><Button onClick={save} disabled={busy}>{busy ? "Saving…" : "Save"}</Button></div>
      </Card>
    </div>
  );
}
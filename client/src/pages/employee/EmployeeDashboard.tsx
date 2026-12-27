import { useEffect, useState } from "react";
import { getDashboard } from "../../api/employee";
import { Card } from "../../components/ui/feedback";
import { Button } from "../../components/ui/controls";
import { Link } from "../../router";

export default function EmployeeDashboard() {
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");
  useEffect(() => { getDashboard().then(setD).catch((e) => setErr(e.message)); }, []);
  if (err) return <div className="p-6"><p className="err">{err}</p></div>;
  if (!d) return <div className="p-6">Loading…</div>;
  return (
    <div className="p-6 space-y-4">
      <Card>
        <h2 className="text-lg font-semibold">Profile completion</h2>
        <div className="w-full bg-gray-200 rounded h-3 mt-2">
          <div className="bg-blue-600 h-3 rounded" style={{ width: `${d.completion_percent}%` }} />
        </div>
        <p className="mt-1 text-sm">{d.completion_percent}%</p>
        <p className="text-sm">Status: {d.profile_status}</p>
        <p className="text-sm">Next step: {d.next_step}</p>
        <p className="text-sm">CV status: {d.cv_status ?? "none"}</p>
      </Card>
      <div className="flex gap-2">
        <Link to="/app/employee/cv-upload"><Button>Upload CV</Button></Link>
        <Link to="/app/employee/preferences"><Button variant="sec">Preferences</Button></Link>
      </div>
    </div>
  );
}
import { useState } from "react";
import { createCVUploadIntent, confirmCVUpload } from "../../api/employee";
import { Card } from "../../components/ui/feedback";
import { Button } from "../../components/ui/controls";
import { Alert } from "../../components/ui/feedback";

export default function CVUpload() {
  const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  async function upload() {
    if (!file) return;
    setBusy(true);
    try {
      const intent = await createCVUploadIntent(file.name, file.type, file.size);
      const fd = new FormData();
      for (const [k, v] of Object.entries(intent.fields)) fd.append(k, v);
      fd.append("file", file);
      const res = await fetch(intent.url, { method: "POST", body: fd });
      if (!res.ok) throw new Error(`Upload failed (${res.status})`);
      await confirmCVUpload(intent.intent_id);
      setMsg("Uploaded");
    } catch (e: any) { setMsg(e.message); }
    finally { setBusy(false); }
  }
  return (
    <div className="p-6 space-y-4">
      <Card>
        <h2 className="text-lg font-semibold">Upload CV</h2>
        <input type="file" accept=".pdf,.docx" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        <div className="mt-3"><Button onClick={upload} disabled={!file || busy}>{busy ? "Uploading…" : "Upload"}</Button></div>
        {msg && <Alert variant="info">{msg}</Alert>}
      </Card>
    </div>
  );
}
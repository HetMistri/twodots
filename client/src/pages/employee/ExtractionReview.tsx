import { useEffect, useState } from "react";
import { getCVExtraction, patchCVExtraction } from "../../api/employee";
import { listSubcategories } from "../../api";
import { Card } from "../../components/ui/feedback";
import { Button, Field, Select } from "../../components/ui/controls";
import { Link } from "../../router";

export default function ExtractionReview() {
  const [ext, setExt] = useState<any>(null);
  const [subs, setSubs] = useState<any[]>([]);
  const [sub, setSub] = useState<number | "">("");
  useEffect(() => {
    getCVExtraction().then((d) => { setExt(d); setSub(d.suggested_category ?? ""); }).catch(() => {});
    listSubcategories({ is_active: true }).then((d: any) => setSubs(d.results ?? d ?? [])).catch(() => {});
  }, []);
  if (!ext) return <div className="p-6">Loading…</div>;
  const f = ext.extracted_fields || {};
  return (
    <div className="p-6 space-y-4">
      <Card>
        <h2 className="text-lg font-semibold">Review extraction</h2>
        <p className="text-sm">Confidence: {ext.confidence ?? "n/a"}</p>
        <Field id="cat" label="Subcategory">
          <Select id="cat" value={sub} onChange={(e) => setSub(Number(e.target.value) || "")}>
            <option value="">—</option>
            {subs.map((c: any) => {
              const categoryName = (c as { category_name?: string }).category_name;
              const label = categoryName ? `${categoryName} — ${c.name}` : c.name;
              return <option key={c.id} value={c.id}>{label}</option>;
            })}
          </Select>
        </Field>
        <div className="mt-3 flex gap-2">
          <Button onClick={() => patchCVExtraction({ suggested_category: sub ? Number(sub) : null }).then(setExt)}>Save corrections</Button>
          <Link to="/app/employee/profile-confirm"><Button variant="sec">Confirm</Button></Link>
        </div>
        <pre className="text-xs mt-3">{JSON.stringify(f, null, 2)}</pre>
      </Card>
    </div>
  );
}
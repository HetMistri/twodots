import { useCallback, useEffect, useMemo, useState } from "react";
import RoleShell from "../layouts/RoleShell";
import { useAuth } from "../auth";
import { Alert, Card, EmptyState, Skeleton, Badge, Toast, ErrorSummary } from "../components/ui/feedback";
import { Button, Field, Input, Select } from "../components/ui/controls";
import {
  adminListCategories, adminListSubcategories, adminListProfilePrices,
  adminCreateProfilePrice, adminPatchProfilePrice, adminResolvePrice,
} from "../api";
import type { AdminCategory, AdminSubcategory, PriceResolution, ProfilePrice } from "../api";
import { ApiError } from "../api";

type ScopeType = "category" | "subcategory";

/**
 * Integer-safe rupees -> paise. Accepts only ^\d+(\.\d{1,2})?$ and computes
 * whole*100 + zero-padded fraction — never float multiplication of a decimal.
 * Returns null for empty/invalid/zero/unsafe values.
 */
function rupeesToPaise(raw: string): number | null {
  const s = raw.trim();
  if (!/^\d+(\.\d{1,2})?$/.test(s)) return null;
  const [whole = "", frac = ""] = s.split(".");
  const paise = Number(whole) * 100 + Number((frac + "00").slice(0, 2));
  if (!Number.isSafeInteger(paise) || paise <= 0) return null;
  return paise;
}

function formatPaise(pricePaise: number, currency: string): string {
  const sign = pricePaise < 0 ? "-" : "";
  const abs = Math.abs(pricePaise);
  const rupees = Math.floor(abs / 100);
  const paise = abs % 100;
  return `${sign}${rupees}.${String(paise).padStart(2, "0")} ${currency}`;
}

export default function AdminProfilePrices() {
  const { user, permissions } = useAuth();
  const role = user?.role;
  const canWrite =
    role === "superadmin" ||
    permissions.includes("manage_profile_prices") ||
    (user?.permissions ?? []).includes("manage_profile_prices");

  const [prices, setPrices] = useState<ProfilePrice[]>([]);
  const [cats, setCats] = useState<AdminCategory[]>([]);
  const [subs, setSubs] = useState<AdminSubcategory[]>([]);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // create form
  const [scopeType, setScopeType] = useState<ScopeType>("category");
  const [catId, setCatId] = useState("");
  const [subId, setSubId] = useState("");
  const [rupees, setRupees] = useState("");
  const [effective, setEffective] = useState("");
  const [priceErr, setPriceErr] = useState<string | undefined>(undefined);

  // resolve preview
  const [previewScope, setPreviewScope] = useState<ScopeType>("category");
  const [previewCat, setPreviewCat] = useState("");
  const [previewSub, setPreviewSub] = useState("");
  const [previewAt, setPreviewAt] = useState("");
  const [previewResult, setPreviewResult] = useState<PriceResolution | null>(null);
  const [previewUnavailable, setPreviewUnavailable] = useState(false);
  const [previewErr, setPreviewErr] = useState<string | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setErr(null);
    try {
      const [p, c, s] = await Promise.all([
        adminListProfilePrices(),
        adminListCategories({ is_active: true }),
        adminListSubcategories({ is_active: true }),
      ]);
      setPrices(p);
      setCats(c);
      setSubs(s);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to load");
    } finally { setLoading(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);

  const catNameById = useMemo(() => new Map(cats.map((c) => [c.id, c.name])), [cats]);
  const subById = useMemo(() => new Map(subs.map((s) => [s.id, s])), [subs]);
  const subsForCreateCat = useMemo(
    () => (catId ? subs.filter((s) => s.category === Number(catId)) : subs),
    [subs, catId],
  );
  const subsForPreviewCat = useMemo(
    () => (previewCat ? subs.filter((s) => s.category === Number(previewCat)) : subs),
    [subs, previewCat],
  );

  function scopeLabel(p: ProfilePrice): string {
    if (p.scope_type === "subcategory") {
      const subName = p.subcategory_name ?? (p.subcategory != null ? subById.get(p.subcategory)?.name : undefined);
      const parentId = p.subcategory != null ? subById.get(p.subcategory)?.category : undefined;
      const parentName = p.category_name ?? (parentId != null ? catNameById.get(parentId) : undefined);
      if (subName && parentName) return `${parentName} / ${subName}`;
      if (subName) return subName;
      return `Subcategory #${p.subcategory ?? "—"}`;
    }
    return p.category_name ?? (p.category != null ? catNameById.get(p.category) : undefined) ?? `Category #${p.category ?? "—"}`;
  }

  async function create() {
    if (!canWrite || busy) return;
    setPriceErr(undefined);
    setErr(null);
    if (scopeType === "category" && !catId) { setErr("Select a category."); return; }
    if (scopeType === "subcategory" && !subId) { setErr("Select a subcategory."); return; }
    if (!effective) { setErr("Select an effective-from date."); return; }
    const paise = rupeesToPaise(rupees);
    if (paise === null) {
      setPriceErr("Enter a price like 499 or 499.50 (more than zero, up to two decimal places).");
      return;
    }
    if (!Number.isSafeInteger(paise)) {
      setPriceErr("That price is too large.");
      return;
    }
    setBusy(true);
    try {
      await adminCreateProfilePrice(
        scopeType === "category"
          ? { scope_type: "category", category: Number(catId), price_paise: paise, effective_from: effective }
          : { scope_type: "subcategory", subcategory: Number(subId), price_paise: paise, effective_from: effective },
      );
      setToast("Price created.");
      setRupees("");
      setPriceErr(undefined);
      void load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed");
    } finally { setBusy(false); }
  }

  async function retire(p: ProfilePrice) {
    if (!canWrite || busy) return;
    if (!window.confirm(`Retire the price for ${scopeLabel(p)}? This creates no new version — create a new price instead.`)) return;
    setBusy(true); setErr(null);
    try {
      await adminPatchProfilePrice(p.id, { is_active: false });
      setToast("Price retired.");
      void load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed");
    } finally { setBusy(false); }
  }

  async function runPreview() {
    if (!canWrite || previewLoading) return;
    setPreviewResult(null);
    setPreviewUnavailable(false);
    setPreviewErr(null);
    if (previewScope === "category" && !previewCat) { setPreviewErr("Select a category to preview."); return; }
    if (previewScope === "subcategory" && !previewSub) { setPreviewErr("Select a subcategory to preview."); return; }
    setPreviewLoading(true);
    try {
      const at = previewAt ? new Date(previewAt).toISOString() : undefined;
      const result = previewScope === "category"
        ? await adminResolvePrice({ category: Number(previewCat), ...(at ? { at } : {}) })
        : await adminResolvePrice({
            subcategory: Number(previewSub),
            ...(previewCat ? { category: Number(previewCat) } : {}),
            ...(at ? { at } : {}),
          });
      setPreviewResult(result);
    } catch (e) {
      if (e instanceof ApiError && (e.code === "price_unavailable" || e.status === 409)) {
        setPreviewUnavailable(true);
      } else {
        setPreviewErr(e instanceof ApiError ? e.message : "Preview failed. Please try again.");
      }
    } finally { setPreviewLoading(false); }
  }

  return (
    <RoleShell area={user?.role ?? "subadmin"} title="Profile prices">
      <div className="pagehead"><div><h2>Profile prices</h2><p className="sub">Manage category/subcategory profile prices.</p></div></div>
      {toast && <Toast message={toast} onClose={() => setToast(null)} />}
      {err && <ErrorSummary items={[{ label: err }]} />}
      {!canWrite && (
        <Alert variant="warn" title="Read-only view">
          You can view profile prices, but creating, retiring, or previewing prices requires the
          <b> manage_profile_prices</b> permission (superadmins always have it).
        </Alert>
      )}
      {loading ? <Skeleton lines={4} blockHeight={120} /> : (
        <div className="flex-col gap-16">
          <Card>
            <h3>New price</h3>
            <div className="frow mb-16 gap-12">
              <Field id="pp-scope" label="Scope" required>
                <Select
                  id="pp-scope"
                  value={scopeType}
                  disabled={!canWrite || busy}
                  onChange={(e) => { setScopeType(e.target.value as ScopeType); setSubId(""); }}
                >
                  <option value="category">Category</option>
                  <option value="subcategory">Subcategory</option>
                </Select>
              </Field>
              <Field id="pp-cat" label="Category" required>
                <Select
                  id="pp-cat"
                  value={catId}
                  disabled={!canWrite || busy}
                  onChange={(e) => { setCatId(e.target.value); setSubId(""); }}
                >
                  <option value="">Select</option>
                  {cats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </Select>
              </Field>
              {scopeType === "subcategory" && (
                <Field id="pp-sub" label="Subcategory" required hint={!catId ? "Pick a category first to narrow the list." : undefined}>
                  <Select id="pp-sub" value={subId} disabled={!canWrite || busy} onChange={(e) => setSubId(e.target.value)}>
                    <option value="">Select</option>
                    {subsForCreateCat.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </Select>
                </Field>
              )}
              <Field id="pp-price" label="Price (INR)" required error={priceErr} hint="Rupees, e.g. 499 or 499.50">
                <Input
                  id="pp-price"
                  inputMode="decimal"
                  value={rupees}
                  disabled={!canWrite || busy}
                  invalid={!!priceErr}
                  onChange={(e) => { setRupees(e.target.value); if (priceErr) setPriceErr(undefined); }}
                />
              </Field>
              <Field id="pp-eff" label="Effective from" required>
                <Input id="pp-eff" type="date" value={effective} disabled={!canWrite || busy} onChange={(e) => setEffective(e.target.value)} />
              </Field>
              <div className="admin-add-btn">
                <Button variant="pri" disabled={!canWrite || busy} onClick={() => void create()}>Create</Button>
              </div>
            </div>
          </Card>

          <Card>
            <h3>Resolve preview</h3>
            <p className="sub small mb-16">Check which price a buyer would see for a scope at a point in time.</p>
            <div className="frow mb-16 gap-12">
              <Field id="pv-scope" label="Scope" required>
                <Select
                  id="pv-scope"
                  value={previewScope}
                  disabled={!canWrite || previewLoading}
                  onChange={(e) => { setPreviewScope(e.target.value as ScopeType); setPreviewSub(""); setPreviewResult(null); setPreviewUnavailable(false); }}
                >
                  <option value="category">Category</option>
                  <option value="subcategory">Subcategory</option>
                </Select>
              </Field>
              <Field id="pv-cat" label="Category" required={previewScope === "category"}>
                <Select
                  id="pv-cat"
                  value={previewCat}
                  disabled={!canWrite || previewLoading}
                  onChange={(e) => { setPreviewCat(e.target.value); setPreviewSub(""); }}
                >
                  <option value="">Select</option>
                  {cats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </Select>
              </Field>
              {previewScope === "subcategory" && (
                <Field id="pv-sub" label="Subcategory" required hint={!previewCat ? "Pick a category first to narrow the list." : undefined}>
                  <Select id="pv-sub" value={previewSub} disabled={!canWrite || previewLoading} onChange={(e) => setPreviewSub(e.target.value)}>
                    <option value="">Select</option>
                    {subsForPreviewCat.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </Select>
                </Field>
              )}
              <Field id="pv-at" label="At (optional)" hint="Defaults to now.">
                <Input id="pv-at" type="datetime-local" value={previewAt} disabled={!canWrite || previewLoading} onChange={(e) => setPreviewAt(e.target.value)} />
              </Field>
              <div className="admin-add-btn">
                <Button variant="pri" disabled={!canWrite || previewLoading} onClick={() => void runPreview()}>
                  {previewLoading ? "Checking…" : "Preview price"}
                </Button>
              </div>
            </div>
            {previewErr && <ErrorSummary items={[{ label: previewErr }]} />}
            {previewUnavailable && (
              <Alert variant="warn" title="No price available">
                No active price is in effect for this scope at that time. The profile would not be purchasable yet.
              </Alert>
            )}
            {previewResult && (
              <dl className="kv">
                <dt>Price</dt>
                <dd>{formatPaise(previewResult.price_paise, previewResult.currency)}</dd>
                <dt>Version</dt>
                <dd>v{previewResult.version}</dd>
                <dt>Scope</dt>
                <dd>
                  {[previewResult.category_name, previewResult.subcategory_name].filter(Boolean).join(" / ") ||
                    (previewResult.scope_type === "category" ? `Category #${previewResult.category ?? "—"}` : `Subcategory #${previewResult.subcategory ?? "—"}`)}
                </dd>
                <dt>Effective from</dt>
                <dd>{previewResult.effective_from}</dd>
              </dl>
            )}
          </Card>

          <Card>
            <h3>Prices</h3>
            {prices.length === 0 ? <EmptyState icon="tag" title="No prices" /> : (
              <div className="tblwrap"><table><thead><tr><th>Scope</th><th>Price</th><th>Version</th><th>Effective</th><th>Status</th><th></th></tr></thead>
                <tbody>{prices.map((p) => (
                  <tr key={p.id}>
                    <td>{scopeLabel(p)}</td>
                    <td>{formatPaise(p.price_paise, p.currency)}</td>
                    <td>v{p.version}</td>
                    <td>{p.effective_from}</td>
                    <td><Badge variant={p.is_active ? "ok" : "neu"}>{p.is_active ? "Active" : "Retired"}</Badge></td>
                    <td>{p.is_active && <Button variant="sec" sm disabled={!canWrite || busy} onClick={() => void retire(p)}>Retire</Button>}</td>
                  </tr>
                ))}</tbody></table></div>
            )}
          </Card>
        </div>
      )}
    </RoleShell>
  );
}

import { useCallback, useEffect, useMemo, useState } from "react";
import RoleShell from "../layouts/RoleShell";
import { useAuth } from "../auth";
import { Alert, Card, EmptyState, Skeleton, Badge, Toast, ErrorSummary } from "../components/ui/feedback";
import { Button, Field, Input, Select } from "../components/ui/controls";
import {
  adminListCategories, adminListSubcategories, adminListSkills,
  adminCreateCategory, adminPatchCategory,
  adminCreateSubcategory, adminPatchSubcategory,
  adminCreateSkill, adminPatchSkill,
} from "../api";
import type { AdminCategory, AdminSkill, AdminSubcategory } from "../api";
import { ApiError } from "../api";

type Kind = "category" | "subcategory" | "skill";
type ActiveFilter = "active" | "inactive" | "all";
type EditState = { kind: Kind; id: number; name: string; slug: string };

/** lowercase, non-alphanumeric runs -> single hyphen, trim leading/trailing hyphens. */
function deriveSlug(name: string): string {
  return name
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+/, "")
    .replace(/-+$/, "");
}

function sortByName<T extends { name: string }>(items: T[]): T[] {
  return [...items].sort((a, b) => a.name.localeCompare(b.name));
}

function CatalogRow(props: {
  kind: Kind;
  name: string;
  slug: string;
  isActive: boolean;
  meta?: string;
  canWrite: boolean;
  editing: boolean;
  editName: string;
  editSlug: string;
  onEditName: (v: string) => void;
  onEditSlug: (v: string) => void;
  onStartEdit: () => void;
  onSaveEdit: () => void;
  onCancelEdit: () => void;
  onToggle: () => void;
}) {
  const idPrefix = `${props.kind}-${props.slug}`;
  return (
    <li className="row gap-8 admin-catalog-row">
      {props.editing ? (
        <>
          <Field id={`edit-name-${idPrefix}`} label="Name">
            <Input
              id={`edit-name-${idPrefix}`}
              value={props.editName}
              disabled={!props.canWrite}
              onChange={(e) => props.onEditName(e.target.value)}
            />
          </Field>
          {props.kind === "category" && (
            <Field id={`edit-slug-${idPrefix}`} label="Slug" hint="Category slugs can be edited.">
              <Input
                id={`edit-slug-${idPrefix}`}
                value={props.editSlug}
                disabled={!props.canWrite}
                onChange={(e) => props.onEditSlug(e.target.value)}
              />
            </Field>
          )}
          <Button variant="pri" sm disabled={!props.canWrite} onClick={props.onSaveEdit}>Save</Button>
          <Button variant="ghost" sm disabled={!props.canWrite} onClick={props.onCancelEdit}>Cancel</Button>
        </>
      ) : (
        <>
          <span className="fw-600">{props.name}</span>
          <span className="cap">/{props.slug}</span>
          {props.meta && <span className="cap">{props.meta}</span>}
          <Badge variant={props.isActive ? "ok" : "neu"}>{props.isActive ? "Active" : "Inactive"}</Badge>
          <span className="flex-1" />
          <Button variant="sec" sm disabled={!props.canWrite} onClick={props.onStartEdit}>Rename</Button>
          <Button variant="sec" sm disabled={!props.canWrite} onClick={props.onToggle}>
            {props.isActive ? "Deactivate" : "Activate"}
          </Button>
        </>
      )}
    </li>
  );
}

export default function AdminCategoriesSkills() {
  const { user, permissions } = useAuth();
  const role = user?.role;
  const canWrite =
    role === "superadmin" ||
    permissions.includes("manage_categories") ||
    (user?.permissions ?? []).includes("manage_categories");

  const [cats, setCats] = useState<AdminCategory[]>([]);
  const [catMap, setCatMap] = useState<AdminCategory[]>([]);
  const [subs, setSubs] = useState<AdminSubcategory[]>([]);
  const [skills, setSkills] = useState<AdminSkill[]>([]);
  const [filter, setFilter] = useState<ActiveFilter>("active");
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [newCat, setNewCat] = useState("");
  const [newSkill, setNewSkill] = useState("");
  const [newSubName, setNewSubName] = useState("");
  const [newSubCat, setNewSubCat] = useState("");
  const [editing, setEditing] = useState<EditState | null>(null);

  const catNameById = useMemo(() => {
    const m = new Map<number, string>();
    for (const c of catMap) m.set(c.id, c.name);
    for (const c of cats) if (!m.has(c.id)) m.set(c.id, c.name);
    return m;
  }, [catMap, cats]);

  const load = useCallback(async () => {
    setLoading(true);
    setErr(null);
    const isActive = filter === "active" ? true : filter === "inactive" ? false : undefined;
    async function fetchFiltered<T extends { id: number }>(
      fn: (q?: { is_active?: boolean }) => Promise<T[]>,
    ): Promise<T[]> {
      if (isActive !== undefined) return fn({ is_active: isActive });
      const [a, b] = await Promise.all([fn({ is_active: true }), fn({ is_active: false })]);
      const merged = new Map<number, T>();
      for (const row of [...a, ...b]) merged.set(row.id, row);
      return [...merged.values()];
    }
    try {
      // catMap always spans active+inactive so parent names/category select
      // resolve whichever filter is showing.
      const allCatsPromise = Promise.all([
        adminListCategories({ is_active: true }),
        adminListCategories({ is_active: false }),
      ]).then(([a, b]) => {
        const merged = new Map<number, AdminCategory>();
        for (const row of [...a, ...b]) merged.set(row.id, row);
        return [...merged.values()];
      });
      const [c, s, sub, allCats] = await Promise.all([
        fetchFiltered(adminListCategories),
        fetchFiltered(adminListSkills),
        fetchFiltered(adminListSubcategories),
        allCatsPromise,
      ]);
      setCats(sortByName(c));
      setCatMap(sortByName(allCats));
      setSkills(sortByName(s));
      setSubs(sortByName(sub));
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { void load(); }, [load]);

  function fail(e: unknown) {
    setErr(e instanceof ApiError ? e.message : "Something went wrong. Please try again.");
  }

  async function addCat() {
    if (!canWrite || busy) return;
    const name = newCat.trim();
    const slug = deriveSlug(name);
    if (!name || !slug) { setErr("Enter a category name that produces a valid slug (letters or numbers)."); return; }
    setBusy(true); setErr(null);
    try {
      await adminCreateCategory({ name, slug });
      setNewCat(""); setToast("Category created."); void load();
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  async function addSkill() {
    if (!canWrite || busy) return;
    const name = newSkill.trim();
    const slug = deriveSlug(name);
    if (!name || !slug) { setErr("Enter a skill name that produces a valid slug (letters or numbers)."); return; }
    setBusy(true); setErr(null);
    try {
      await adminCreateSkill({ name, slug });
      setNewSkill(""); setToast("Skill created."); void load();
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  async function addSub() {
    if (!canWrite || busy) return;
    const name = newSubName.trim();
    const slug = deriveSlug(name);
    if (!name || !slug) { setErr("Enter a subcategory name that produces a valid slug (letters or numbers)."); return; }
    if (!newSubCat) { setErr("Select a parent category for the subcategory."); return; }
    setBusy(true); setErr(null);
    try {
      await adminCreateSubcategory({ name, slug, category: Number(newSubCat) });
      setNewSubName(""); setNewSubCat(""); setToast("Subcategory created."); void load();
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  async function toggle(kind: Kind, item: { id: number; name: string; is_active: boolean }) {
    if (!canWrite || busy) return;
    if (item.is_active && !window.confirm(`Deactivate "${item.name}"? It will no longer be offered for new assignments.`)) return;
    setBusy(true); setErr(null);
    try {
      const body = { is_active: !item.is_active };
      if (kind === "category") await adminPatchCategory(item.id, body);
      else if (kind === "subcategory") await adminPatchSubcategory(item.id, body);
      else await adminPatchSkill(item.id, body);
      setToast(item.is_active ? "Deactivated." : "Activated.");
      void load();
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  function startEdit(kind: Kind, item: { id: number; name: string; slug: string }) {
    setEditing({ kind, id: item.id, name: item.name, slug: item.slug });
    setErr(null);
  }

  async function saveEdit() {
    if (!canWrite || busy || !editing) return;
    const name = editing.name.trim();
    if (!name) { setErr("Name cannot be blank."); return; }
    setBusy(true); setErr(null);
    try {
      if (editing.kind === "category") {
        const slug = deriveSlug(editing.slug);
        if (!slug) { setErr("Enter a slug with letters or numbers."); setBusy(false); return; }
        await adminPatchCategory(editing.id, { name, slug });
      } else if (editing.kind === "subcategory") {
        // Subcategory slug is immutable on the backend — never send it.
        await adminPatchSubcategory(editing.id, { name });
      } else {
        // Skill slug is immutable on the backend — never send it.
        await adminPatchSkill(editing.id, { name });
      }
      setEditing(null);
      setToast("Saved.");
      void load();
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  const filterLabel = filter === "active" ? "active" : filter === "inactive" ? "inactive" : "";

  return (
    <RoleShell area={user?.role ?? "subadmin"} title="Categories & skills">
      <div className="pagehead"><div><h2>Categories &amp; skills</h2><p className="sub">Manage catalog categories, subcategories and skills.</p></div></div>
      {toast && <Toast message={toast} onClose={() => setToast(null)} />}
      {err && <ErrorSummary items={[{ label: err }]} />}
      {!canWrite && (
        <Alert variant="warn" title="Read-only view">
          You can view categories, subcategories and skills, but making changes requires the
          <b> manage_categories</b> permission (superadmins always have it).
        </Alert>
      )}
      <div className="row mb-16 gap-12 admin-filter-row">
        <span className="small fw-600">Show</span>
        <div className="seg" role="group" aria-label="Filter by status">
          {(["active", "inactive", "all"] as const).map((f) => (
            <button key={f} type="button" aria-selected={filter === f} onClick={() => setFilter(f)}>
              {f === "active" ? "Active" : f === "inactive" ? "Inactive" : "All"}
            </button>
          ))}
        </div>
      </div>
      {loading ? <Skeleton lines={4} blockHeight={120} /> : (
        <div className="flex-col gap-16">
          <Card>
            <h3>Categories</h3>
            <div className="frow mb-16 gap-12">
              <Field
                id="new-cat"
                label="New category"
                required
                hint={newCat.trim() ? `Slug: ${deriveSlug(newCat) || "(enter letters or numbers)"}` : undefined}
              >
                <Input id="new-cat" value={newCat} disabled={!canWrite || busy} onChange={(e) => setNewCat(e.target.value)} />
              </Field>
              <div className="admin-add-btn">
                <Button variant="pri" disabled={!canWrite || busy || !deriveSlug(newCat)} onClick={addCat}>Add category</Button>
              </div>
            </div>
            {cats.length === 0 ? <EmptyState icon="layers" title={`No ${filterLabel} categories`} /> : (
              <ul className="admin-catalog-list">
                {cats.map((c) => (
                  <CatalogRow
                    key={c.id}
                    kind="category"
                    name={c.name}
                    slug={c.slug}
                    isActive={c.is_active}
                    canWrite={canWrite}
                    editing={editing?.kind === "category" && editing.id === c.id}
                    editName={editing?.name ?? c.name}
                    editSlug={editing?.slug ?? c.slug}
                    onEditName={(v) => setEditing((e) => (e ? { ...e, name: v } : e))}
                    onEditSlug={(v) => setEditing((e) => (e ? { ...e, slug: v } : e))}
                    onStartEdit={() => startEdit("category", c)}
                    onSaveEdit={() => void saveEdit()}
                    onCancelEdit={() => setEditing(null)}
                    onToggle={() => void toggle("category", c)}
                  />
                ))}
              </ul>
            )}
          </Card>

          <Card>
            <h3>Subcategories</h3>
            <div className="frow mb-16 gap-12">
              <Field
                id="new-sub"
                label="New subcategory"
                required
                hint={newSubName.trim() ? `Slug: ${deriveSlug(newSubName) || "(enter letters or numbers)"}` : undefined}
              >
                <Input id="new-sub" value={newSubName} disabled={!canWrite || busy} onChange={(e) => setNewSubName(e.target.value)} />
              </Field>
              <Field id="new-sub-cat" label="Parent category" required>
                <Select id="new-sub-cat" value={newSubCat} disabled={!canWrite || busy} onChange={(e) => setNewSubCat(e.target.value)}>
                  <option value="">Select a category</option>
                  {catMap.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </Select>
              </Field>
              <div className="admin-add-btn">
                <Button variant="pri" disabled={!canWrite || busy || !deriveSlug(newSubName) || !newSubCat} onClick={addSub}>Add subcategory</Button>
              </div>
            </div>
            {subs.length === 0 ? <EmptyState icon="layers" title={`No ${filterLabel} subcategories`} /> : (
              <ul className="admin-catalog-list">
                {subs.map((s) => (
                  <CatalogRow
                    key={s.id}
                    kind="subcategory"
                    name={s.name}
                    slug={s.slug}
                    isActive={s.is_active}
                    meta={catNameById.get(s.category) ?? `Category #${s.category}`}
                    canWrite={canWrite}
                    editing={editing?.kind === "subcategory" && editing.id === s.id}
                    editName={editing?.name ?? s.name}
                    editSlug={editing?.slug ?? s.slug}
                    onEditName={(v) => setEditing((e) => (e ? { ...e, name: v } : e))}
                    onEditSlug={(v) => setEditing((e) => (e ? { ...e, slug: v } : e))}
                    onStartEdit={() => startEdit("subcategory", s)}
                    onSaveEdit={() => void saveEdit()}
                    onCancelEdit={() => setEditing(null)}
                    onToggle={() => void toggle("subcategory", s)}
                  />
                ))}
              </ul>
            )}
          </Card>

          <Card>
            <h3>Skills</h3>
            <div className="frow mb-16 gap-12">
              <Field
                id="new-skill"
                label="New skill"
                required
                hint={newSkill.trim() ? `Slug: ${deriveSlug(newSkill) || "(enter letters or numbers)"}` : undefined}
              >
                <Input id="new-skill" value={newSkill} disabled={!canWrite || busy} onChange={(e) => setNewSkill(e.target.value)} />
              </Field>
              <div className="admin-add-btn">
                <Button variant="pri" disabled={!canWrite || busy || !deriveSlug(newSkill)} onClick={addSkill}>Add skill</Button>
              </div>
            </div>
            {skills.length === 0 ? <EmptyState icon="spark" title={`No ${filterLabel} skills`} /> : (
              <ul className="admin-catalog-list">
                {skills.map((s) => (
                  <CatalogRow
                    key={s.id}
                    kind="skill"
                    name={s.name}
                    slug={s.slug}
                    isActive={s.is_active}
                    canWrite={canWrite}
                    editing={editing?.kind === "skill" && editing.id === s.id}
                    editName={editing?.name ?? s.name}
                    editSlug={editing?.slug ?? s.slug}
                    onEditName={(v) => setEditing((e) => (e ? { ...e, name: v } : e))}
                    onEditSlug={(v) => setEditing((e) => (e ? { ...e, slug: v } : e))}
                    onStartEdit={() => startEdit("skill", s)}
                    onSaveEdit={() => void saveEdit()}
                    onCancelEdit={() => setEditing(null)}
                    onToggle={() => void toggle("skill", s)}
                  />
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}
    </RoleShell>
  );
}

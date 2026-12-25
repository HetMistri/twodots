import { useCallback, useEffect, useState } from "react";
import RoleShell from "../layouts/RoleShell";
import { useAuth } from "../auth";
import { Alert, Card, EmptyState, Skeleton, Toast, ErrorSummary } from "../components/ui/feedback";
import { Button, Field, Input, Textarea, Checkbox } from "../components/ui/controls";
import {
  getPlatformSettings, patchPlatformSettings, listPlatformRevisions,
} from "../api";
import type { PlatformSettings, PlatformRevision, PlatformSettingsPatch } from "../api";
import { ApiError } from "../api";

const MIB = 1048576;
const MIN_BYTES = 1 * MIB;
const MAX_BYTES = 20 * MIB;

/** Integer MB display: up to 6 decimal places, trailing zeros trimmed. */
function bytesToMbDisplay(bytes: number): string {
  const whole = Math.floor(bytes / MIB);
  const fracBytes = bytes - whole * MIB;
  if (fracBytes === 0) return String(whole);
  const frac6 = Math.round((fracBytes * 1000000) / MIB);
  const frac = String(frac6).padStart(6, "0").replace(/0+$/, "");
  return frac ? `${whole}.${frac}` : String(whole);
}

/** Parse an MB decimal string to bytes with integer math only. Null if invalid. */
function mbToBytes(raw: string): number | null {
  const s = raw.trim();
  if (!/^\d+(\.\d{1,6})?$/.test(s)) return null;
  const [wholeRaw = "", fracRaw = ""] = s.split(".");
  const whole = Number(wholeRaw);
  const fracPadded = (fracRaw + "000000").slice(0, 6);
  const fracNum = fracRaw ? Number(fracPadded) : 0;
  // fracNum / 1e6 of a MiB, rounded to nearest byte using integer arithmetic.
  const fracBytes = Math.floor((fracNum * MIB + 500000) / 1000000);
  const bytes = whole * MIB + fracBytes;
  if (!Number.isSafeInteger(bytes)) return null;
  return bytes;
}

/** "PDF, .Docx,," -> ["pdf", "docx"] */
function parseAllowedTypes(raw: string): string[] {
  const out: string[] = [];
  for (const part of raw.split(",")) {
    const t = part.trim().toLowerCase().replace(/^\.+/, "");
    if (t && !out.includes(t)) out.push(t);
  }
  return out;
}

type FieldErrs = { cvMb?: string; ticketMb?: string; types?: string; email?: string };

export default function AdminPlatformSettings() {
  const { user, permissions } = useAuth();
  const role = user?.role;
  const canWrite =
    role === "superadmin" ||
    permissions.includes("manage_platform_settings") ||
    (user?.permissions ?? []).includes("manage_platform_settings");

  const [settings, setSettings] = useState<PlatformSettings | null>(null);
  const [revisions, setRevisions] = useState<PlatformRevision[]>([]);
  const [revErr, setRevErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [fieldErrs, setFieldErrs] = useState<FieldErrs>({});

  const [cvMb, setCvMb] = useState("");
  const [ticketMb, setTicketMb] = useState("");
  const [allowedTypes, setAllowedTypes] = useState("");
  const [supportEmail, setSupportEmail] = useState("");
  const [slaNote, setSlaNote] = useState("");
  const [ticketEnabled, setTicketEnabled] = useState(true);

  const syncForm = useCallback((s: PlatformSettings) => {
    setCvMb(bytesToMbDisplay(s.cv_max_size_bytes));
    setTicketMb(bytesToMbDisplay(s.ticket_attachment_max_size_bytes));
    setAllowedTypes((s.allowed_cv_types ?? []).join(", "));
    setSupportEmail(s.support_email ?? "");
    setSlaNote(s.ticket_sla_note ?? "");
    setTicketEnabled(!!s.ticket_attachments_enabled);
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setErr(null);
    try {
      const s = await getPlatformSettings();
      setSettings(s);
      syncForm(s);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to load settings");
      setLoading(false);
      return;
    } finally {
      setLoading(false);
    }
    // Revision history requires manage_platform_settings on the backend;
    // a read-only viewer still gets the settings above, just no history.
    try {
      const r = await listPlatformRevisions();
      setRevisions(r);
      setRevErr(null);
    } catch (e) {
      setRevisions([]);
      setRevErr(e instanceof ApiError ? e.message : "Revision history unavailable");
    }
  }, [syncForm]);

  useEffect(() => { void load(); }, [load]);

  async function save() {
    if (!canWrite || saving || !settings) return;
    setErr(null);
    const errs: FieldErrs = {};

    const cvBytes = mbToBytes(cvMb);
    if (cvBytes === null) errs.cvMb = "Enter a size in MB, e.g. 5 or 5.5.";
    else if (cvBytes < MIN_BYTES || cvBytes > MAX_BYTES) errs.cvMb = "CV max size must be between 1 and 20 MB.";

    const ticketBytes = mbToBytes(ticketMb);
    if (ticketBytes === null) errs.ticketMb = "Enter a size in MB, e.g. 5 or 5.5.";
    else if (ticketBytes < MIN_BYTES || ticketBytes > MAX_BYTES) errs.ticketMb = "Ticket attachment max size must be between 1 and 20 MB.";

    const types = parseAllowedTypes(allowedTypes);
    if (types.length === 0) errs.types = "List at least one allowed CV type, e.g. pdf, docx.";

    const email = supportEmail.trim();
    if (!email) errs.email = "Support email is required.";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errs.email = "Enter a valid email address.";

    setFieldErrs(errs);
    if (Object.keys(errs).length > 0) return;
    if (cvBytes === null || ticketBytes === null) return;

    const patch: PlatformSettingsPatch = {};
    if (cvBytes !== settings.cv_max_size_bytes) patch.cv_max_size_bytes = cvBytes;
    if (ticketBytes !== settings.ticket_attachment_max_size_bytes) patch.ticket_attachment_max_size_bytes = ticketBytes;
    if (types.join(",") !== (settings.allowed_cv_types ?? []).join(",")) patch.allowed_cv_types = types;
    if (email !== settings.support_email) patch.support_email = email;
    if (ticketEnabled !== !!settings.ticket_attachments_enabled) patch.ticket_attachments_enabled = ticketEnabled;
    if (slaNote !== (settings.ticket_sla_note ?? "")) patch.ticket_sla_note = slaNote;

    if (Object.keys(patch).length === 0) {
      setToast("No changes to save.");
      return;
    }

    setSaving(true);
    try {
      const resp = await patchPlatformSettings(patch);
      setSettings(resp.settings);
      syncForm(resp.settings);
      setFieldErrs({});
      setToast(`Settings saved (revision ${resp.revision}).`);
      void load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to save settings");
    } finally { setSaving(false); }
  }

  return (
    <RoleShell area={user?.role ?? "superadmin"} title="Platform settings">
      <div className="pagehead"><div><h2>Platform settings</h2><p className="sub">Configure platform-wide settings.</p></div></div>
      {toast && <Toast message={toast} onClose={() => setToast(null)} />}
      {err && <ErrorSummary items={[{ label: err }]} />}
      {!canWrite && (
        <Alert variant="warn" title="Read-only view">
          You can view platform settings, but saving changes requires the
          <b> manage_platform_settings</b> permission (superadmins always have it).
        </Alert>
      )}
      {loading ? <Skeleton lines={4} blockHeight={120} /> : settings ? (
        <div className="flex-col gap-16">
          <Card>
            <h3>Settings</h3>
            {settings.updated_at && <p className="cap mb-16">Last updated {settings.updated_at}</p>}
            <div className="frow gap-12">
              <Field
                id="ps-cv-size"
                label="CV max size (MB)"
                required
                error={fieldErrs.cvMb}
                hint={fieldErrs.cvMb ? undefined : `Currently ${settings.cv_max_size_bytes} bytes. Between 1 and 20 MB.`}
              >
                <Input
                  id="ps-cv-size"
                  inputMode="decimal"
                  value={cvMb}
                  disabled={!canWrite || saving}
                  invalid={!!fieldErrs.cvMb}
                  onChange={(e) => setCvMb(e.target.value)}
                />
              </Field>
              <Field
                id="ps-ticket-size"
                label="Ticket attachment max size (MB)"
                required
                error={fieldErrs.ticketMb}
                hint={fieldErrs.ticketMb ? undefined : `Currently ${settings.ticket_attachment_max_size_bytes} bytes. Between 1 and 20 MB.`}
              >
                <Input
                  id="ps-ticket-size"
                  inputMode="decimal"
                  value={ticketMb}
                  disabled={!canWrite || saving}
                  invalid={!!fieldErrs.ticketMb}
                  onChange={(e) => setTicketMb(e.target.value)}
                />
              </Field>
              <Field
                id="ps-types"
                label="Allowed CV types"
                required
                error={fieldErrs.types}
                hint={fieldErrs.types ? undefined : "Comma-separated, e.g. pdf, docx. Leading dots are removed."}
              >
                <Input
                  id="ps-types"
                  value={allowedTypes}
                  disabled={!canWrite || saving}
                  invalid={!!fieldErrs.types}
                  onChange={(e) => setAllowedTypes(e.target.value)}
                />
              </Field>
              <Field id="ps-email" label="Support email" required error={fieldErrs.email}>
                <Input
                  id="ps-email"
                  type="email"
                  value={supportEmail}
                  disabled={!canWrite || saving}
                  invalid={!!fieldErrs.email}
                  onChange={(e) => setSupportEmail(e.target.value)}
                />
              </Field>
            </div>
            <Field id="ps-sla" label="Ticket SLA note" hint="Shown to users raising support tickets (max 300 characters).">
              <Textarea
                id="ps-sla"
                value={slaNote}
                maxLength={300}
                disabled={!canWrite || saving}
                onChange={(e) => setSlaNote(e.target.value)}
              />
            </Field>
            <div className="mb-16">
              <Checkbox id="ps-ticket-enabled" checked={ticketEnabled} disabled={!canWrite || saving} onChange={(e) => setTicketEnabled(e.target.checked)}>
                Ticket attachments enabled
              </Checkbox>
            </div>
            <Button variant="pri" disabled={!canWrite || saving} onClick={() => void save()}>
              {saving ? "Saving…" : "Save settings"}
            </Button>
          </Card>
          <Card>
            <h3>Revisions</h3>
            {revErr ? (
              <Alert variant="info" title="Revision history unavailable">
                {canWrite
                  ? revErr
                  : "Revision history requires the manage_platform_settings permission."}
              </Alert>
            ) : revisions.length === 0 ? <EmptyState icon="scroll" title="No revisions" /> : (
              <ul className="admin-catalog-list">
                {revisions.map((r) => (
                  <li key={r.revision} className="row gap-8 admin-catalog-row">
                    <span className="fw-600">Revision {r.revision}</span>
                    <span className="cap">{r.changed_at}</span>
                    <span className="small">
                      Changed: {(r.changed_keys ?? []).join(", ") || "—"}
                    </span>
                    <span className="cap">
                      by {typeof r.changed_by === "number" ? `#${r.changed_by}` : (r.changed_by ?? "—")}
                    </span>
                    {r.change_reason && <span className="cap">({r.change_reason})</span>}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      ) : (
        <EmptyState icon="set" title="Settings unavailable" danger>
          Platform settings could not be loaded. Use Retry below.
          <div className="mt-14"><Button variant="pri" onClick={() => void load()}>Retry</Button></div>
        </EmptyState>
      )}
    </RoleShell>
  );
}

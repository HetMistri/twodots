import { useCallback, useEffect, useState } from "react";
import { useAuth, type Role } from "../auth";
import { api, ensureCsrf, ApiError } from "../api";
import type { ProfileData } from "../components/profile/ProfileEditForm";
import { Card, Alert, ErrorSummary, Skeleton, Toast, Lockbox, Badge } from "../components/ui/feedback";
import { Button, Field, Input } from "../components/ui/controls";
import Icon from "../components/ui/Icon";
import ProfileEditForm from "../components/profile/ProfileEditForm";
import DeleteAccountDialog from "../components/profile/DeleteAccountDialog";
import ConfirmDialog from "../components/common/ConfirmDialog";
import RoleBadge from "../components/common/RoleBadge";

export type DeletionStatus = {
  status: "none" | "pending" | "scheduled";
  scheduled: boolean;
  deletion_scheduled_at: string | null;
  deletion_reason: string;
  days_remaining: number | null;
  can_cancel: boolean;
};

function formatDate(value: string | null): string {
  if (!value) return "—";
  try {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return value;
    return date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
  } catch {
    return value;
  }
}

export default function SettingsPage() {
  const { user, permissions, logout, authError } = useAuth();
  const role = (user?.role ?? "employee") as Role;
  const has = (code: string) => permissions.includes(code) || role === "superadmin";
  const isEmployee = role === "employee";
  const isEmployer = role === "employer";
  const isSubadmin = role === "subadmin";
  const isSuperadmin = role === "superadmin";

  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [deletion, setDeletion] = useState<DeletionStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadSummary, setLoadSummary] = useState<{ label: string }[]>([]);
  const [toast, setToast] = useState<string | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [actionSummary, setActionSummary] = useState<{ label: string }[]>([]);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setLoadSummary([]);
    try {
      const [profileData, deletionData] = await Promise.all([
        api<ProfileData>("/auth/me/profile"),
        api<DeletionStatus>("/auth/me/deletion-status"),
      ]);
      setProfile(profileData);
      setDeletion(deletionData);
    } catch (err) {
      if (err instanceof ApiError) {
        setLoadSummary([{ label: err.message }]);
      } else {
        setLoadSummary([{ label: "Couldn't load your settings. Please try again." }]);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  // eslint-disable-next-line react/set-state-in-effect
  useEffect(() => { void fetchAll(); }, [fetchAll]);

  const refreshDeletion = useCallback(async () => {
    try {
      const data = await api<DeletionStatus>("/auth/me/deletion-status");
      setDeletion(data);
    } catch (err) {
      if (err instanceof ApiError) {
        setActionSummary([{ label: err.message }]);
      } else {
        setActionSummary([{ label: "Couldn't refresh your deletion status. Please try again." }]);
      }
    }
  }, []);

  async function cancelDeletion() {
    setCancelling(true);
    setActionSummary([]);
    try {
      await ensureCsrf();
      const data = await api<DeletionStatus>("/auth/me/deletion-request/cancel", {
        method: "POST",
        body: JSON.stringify({}),
      });
      setDeletion(data);
      setCancelOpen(false);
      setToast("Account deletion cancelled.");
    } catch (err) {
      if (err instanceof ApiError) {
        setActionSummary([{ label: err.message }]);
      } else {
        setActionSummary([{ label: "Couldn't cancel the deletion. Please try again." }]);
      }
    } finally {
      setCancelling(false);
    }
  }

  function handleScheduled() {
    setActionSummary([]);
    setToast("Account deletion scheduled. Your account remains active during the 31-day grace period and you can cancel before the scheduled date.");
    void refreshDeletion();
  }

  function exportCsv() {
    // Same-origin navigation sends the session cookie automatically; GET needs no CSRF token.
    window.location.href = "/api/v1/auth/me/export-csv";
    setToast("Export started.");
  }

  function changePassword() {
    setToast("Password change flow — other sessions will be revoked on save.");
  }

  async function signOutEverywhere() {
    await logout();
  }

  const features = [
    { icon: "check" as const, text: "Profile updates are audited with your identity." },
    { icon: "check" as const, text: "CSV export downloads your profile data." },
  ];

  const roleLabel = {
    employee: "Employee", employer: "Employer", subadmin: "Subadmin", superadmin: "Superadmin",
  }[role];

  return (
    <>
      <div className="pagehead">
        <div>
          <p className="crumb">{roleLabel} <b>› Settings</b></p>
          <h1>{role === "employee" ? "Settings & security" : role === "superadmin" ? "Platform settings" : "Settings"}</h1>
        </div>
      </div>

      {loading ? (
        <Card style={{ padding: 40 }}>
          <Skeleton lines={4} blockHeight={240} />
        </Card>
      ) : !profile || !deletion ? (
        <Card>
          <ErrorSummary items={loadSummary} />
          <div className="row">
            <Button variant="pri" onClick={() => void fetchAll()}>Retry</Button>
          </div>
        </Card>
      ) : (
        <>
          {(isEmployee || isEmployer) && (
            <Alert variant="info" icon="check" style={{ marginBottom: 16 }}>
              <b>Complete your profile.</b> Skipped registration steps can be finished here — employers can only find you after you confirm your details.
            </Alert>
          )}
          <div className="grid g2">
            {/* Shared: Security card */}
            <Card>
              <h3>Security</h3>
              <p className="small mut" style={{ marginBottom: 14 }}>
                You’ll be signed out everywhere after a change.
              </p>
              <div className="field">
                <label>Current password</label>
                <Input id="sp-cur-pw" type="password" autoComplete="current-password" />
              </div>
              <div className="field">
                <label>New password</label>
                <Input id="sp-new-pw" type="password" autoComplete="new-password" />
              </div>
              <div className="field">
                <label>Confirm new password</label>
                <Input id="sp-conf-pw" type="password" autoComplete="new-password" />
              </div>
              <Button variant="pri" onClick={changePassword}>
                Update password
              </Button>
              <div className="div" style={{ margin: "16px 0" }} />
              <Button variant="sec" onClick={signOutEverywhere} disabled={authError}>
                Sign out everywhere
              </Button>
            </Card>

            {/* Shared: Account + Danger zone stacked */}
            <div className="stack">
              <Card>
                <h3>Account</h3>
                <dl className="kv" style={{ marginTop: 12 }}>
                  <dt>Email</dt>
                  <dd>{profile.email}</dd>
                  <dt>Role</dt>
                  <dd><RoleBadge role={profile.role} /></dd>
                  <dt>Member since</dt>
                  <dd>{formatDate(profile.date_joined)}</dd>
                  <dt>Last login</dt>
                  <dd>{profile.last_login ? new Date(profile.last_login).toLocaleString() : "—"}</dd>
                </dl>
              </Card>

              <div className="div" style={{ margin: "16px 0" }} />

              <Card style={{ borderColor: "#F5C6C6" }}>
                <h3 style={{ color: "var(--danger-d)" }}>Danger zone</h3>
                <p className="small mut" style={{ margin: "8px 0 14px" }}>
                  Account deletion / data export policy is still an open decision (OQ-020) — this shows the confirmation pattern, not a final promise.
                </p>
                <Button variant="sec" onClick={exportCsv} style={{ width: "100%" }}>
                  Request data export
                </Button>
                <div className="row" style={{ gap: 8, marginTop: 10 }}>
                  <Button variant="sec" sm onClick={() => window.open("/api/v1/auth/me/export-csv", "_blank")}>
                    CSV export
                  </Button>
                  <Button variant="dng" sm onClick={() => setDeleteOpen(true)}>
                    Delete account
                  </Button>
                </div>
              </Card>
            </div>
          </div>

          {/* Role-specific content */}
          {isEmployee && (
            <>
              <div className="div" style={{ margin: "24px 0" }} />
              <Card>
                <h3>Profile</h3>
                <ProfileEditForm profile={profile} onUpdated={setProfile} />
              </Card>
              <div className="card" style={{ padding: 16 }}>
                <h3 style={{ marginBottom: 10 }}>Features</h3>
                <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "flex", flexDirection: "column", gap: 8 }}>
                  {features.map((f, i) => (
                    <li key={i} style={{ display: "flex", gap: 10, alignItems: "flex-start" }}>
                      <Icon name={f.icon} size="sm" style={{ marginTop: 2, flex: "none" }} />
                      <span className="small">{f.text}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </>
          )}

          {isEmployer && (
            <>
              <div className="div" style={{ margin: "24px 0" }} />
              <Card>
                <h3>Notifications</h3>
                <div className="stack" style={{ gap: 14, marginTop: 14 }}>
                  <div className="spread">
                    <div>
                      <b style={{ color: "var(--ink-900)" }}>Payment confirmations</b>
                      <p className="cap">Order paid / failed receipts</p>
                    </div>
                    <span className="switch">
                      <input type="checkbox" checked defaultChecked aria-label="Payment confirmations" readOnly />
                      <span className="tr" />
                    </span>
                  </div>
                  <div className="spread">
                    <div>
                      <b style={{ color: "var(--ink-900)" }}>New matching candidates</b>
                      <p className="cap">Weekly digest, max 1/week</p>
                    </div>
                    <span className="switch">
                      <input type="checkbox" checked defaultChecked aria-label="New matching candidates" readOnly />
                      <span className="tr" />
                    </span>
                  </div>
                  <div className="spread">
                    <div>
                      <b style={{ color: "var(--ink-900)" }}>Ticket replies</b>
                    </div>
                    <span className="switch">
                      <input type="checkbox" checked defaultChecked aria-label="Ticket replies" readOnly />
                      <span className="tr" />
                    </span>
                  </div>
                </div>
              </Card>
            </>
          )}

          {isSubadmin && (
            <>
              <div className="div" style={{ margin: "24px 0" }} />
              <div className="grid g2">
                <Card>
                  <h3>Your account</h3>
                  <dl className="kv" style={{ marginTop: 12 }}>
                    <dt>Subadmin</dt>
                    <dd>{profile.full_name}</dd>
                    <dt>Groups</dt>
                    <dd>Ops — Categories &amp; Tickets</dd>
                    <dt>Permissions</dt>
                    <dd>
                      {has("view_users") || has("manage_users") ? "4 granted" : <span className="small mut">—</span>}
                    </dd>
                  </dl>
                  <div className="div" style={{ margin: "16px 0" }} />
                  <Button variant="sec" onClick={changePassword} style={{ width: "100%" }}>
                    Change password
                  </Button>
                </Card>
                <Lockbox title="Platform settings locked">
                  Upload limits, support email &amp; Razorpay operational refs require a dedicated permission — granted separately, never bundled.
                </Lockbox>
              </div>
            </>
          )}

          {isSuperadmin && (
            <>
              <div className="div" style={{ margin: "24px 0" }} />
              <div className="grid g2">
                <Card>
                  <h3>Uploads &amp; support</h3>
                  <div className="frow" style={{ gap: 16 }}>
                    <Field id="su-cv-max" label="CV max size (MB)">
                      <Input id="su-cv-max" type="number" inputMode="numeric" defaultValue="5" readOnly />
                    </Field>
                    <Field id="su-formats" label="Allowed formats">
                      <Input id="su-formats" defaultValue="PDF, DOCX" readOnly />
                    </Field>
                  </div>
                  <Field id="su-support-email" label="Support email">
                    <Input id="su-support-email" defaultValue="support@twodots.example" readOnly />
                  </Field>
                  <Field id="su-sla" label="Ticket SLA note">
                    <Input id="su-sla" defaultValue="First reply within 1 business day" readOnly />
                  </Field>
                  <div className="spread">
                    <div>
                      <b style={{ color: "var(--ink-900)" }}>Ticket attachments</b>
                      <p className="cap">Private storage, same rules as CVs</p>
                    </div>
                    <span className="switch">
                      <input type="checkbox" checked defaultChecked aria-label="Ticket attachments enabled" readOnly />
                      <span className="tr" />
                    </span>
                  </div>
                </Card>

                <div className="stack">
                  <Card>
                    <h3>Razorpay (operational refs only)</h3>
                    <dl className="kv" style={{ marginTop: 12 }}>
                      <dt>Mode</dt>
                      <dd>Live (configured by env)</dd>
                      <dt>Public key</dt>
                      <dd className="num">
                        rzp_live_••••••K2{" "}
                        <Badge variant="neu">safe to show prefix</Badge>
                      </dd>
                      <dt>Webhook secret</dt>
                      <dd>
                        <Badge variant="ok">Set in secrets</Badge>{" "}
                        <span className="cap">never rendered</span>
                      </dd>
                    </dl>
                    <Alert variant="err" icon="lock" style={{ marginTop: 14, padding: "11px 13px" }}>
                      <p className="small">
                        <b>Secrets are managed outside this page</b> and are never shown here.
                      </p>
                    </Alert>
                  </Card>

                  <Card>
                    <h3>Recent revisions</h3>
                    <div className="stack small" style={{ gap: 9, marginTop: 12 }}>
                      <div className="spread">
                        <span>Max CV size 4 MB → <b>5 MB</b></span>
                        <span className="cap">SA · 1 Dec</span>
                      </div>
                      <div className="spread">
                        <span>Support email updated</span>
                        <span className="cap">SA · 18 Nov</span>
                      </div>
                    </div>
                    <div className="div" style={{ margin: "12px 0" }} />
                    <Button variant="pri" style={{ width: "100%" }}>
                      Save settings
                    </Button>
                  </Card>
                </div>
              </div>
            </>
          )}

          {/* Role-specific footbar */}
          <div className="footbar">
            <span style={{ marginLeft: "auto" }} className="row">
              {isEmployee && (
                <>
                  <Button variant="sec" sm href="/app/employee/upload-cv">Upload CV</Button>
                  <Button variant="pri" sm href="/app/employee/review-confirm">Review suggestion</Button>
                </>
              )}
              {isEmployer && (
                <>
                  <Button variant="sec" sm disabled>Preview (locked)</Button>
                  <Button variant="pri" sm href="/app/employer/full-profile">Unlocked profile</Button>
                </>
              )}
              {isSubadmin && (
                <Button variant="sec" sm href="/app/admin/permission-groups">See the 403 pattern</Button>
              )}
              {isSuperadmin && (
                <Button variant="sec" sm href="/app/admin/subadmins-groups">Permission matrix</Button>
              )}
            </span>
          </div>
        </>
      )}

      {profile && (
        <DeleteAccountDialog
          open={deleteOpen}
          email={profile.email}
          onClose={() => setDeleteOpen(false)}
          onScheduled={handleScheduled}
        />
      )}

      <ConfirmDialog
        open={cancelOpen}
        title={deletion?.status === "scheduled" ? "Cancel scheduled deletion?" : "Cancel deletion request?"}
        confirmLabel="Cancel deletion"
        cancelLabel="Back"
        variant="pri"
        busy={cancelling}
        onConfirm={() => void cancelDeletion()}
        onCancel={() => setCancelOpen(false)}
      >
        <ErrorSummary items={actionSummary} />
        <p className="small">
          Your account will stay active and will no longer be scheduled for deletion.
        </p>
      </ConfirmDialog>

      <Toast message={toast} onClose={() => setToast(null)} />
    </>
  );
}

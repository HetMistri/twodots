import { useCallback, useEffect, useRef, useState } from "react";
import AuthSplit from "../../layouts/AuthSplit";
import { Alert, Card, ErrorSummary, Skeleton, Toast } from "../ui/feedback";
import { Button } from "../ui/controls";
import ConfirmDialog from "../common/ConfirmDialog";
import RoleBadge from "../common/RoleBadge";
import StatusBadge from "../common/StatusBadge";
import ProfileEditForm, { type ProfileData } from "./ProfileEditForm";
import DeleteAccountDialog from "./DeleteAccountDialog";
import { api, ensureCsrf, ApiError } from "../../api";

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

export default function SettingsPanel() {
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [deletion, setDeletion] = useState<DeletionStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadSummary, setLoadSummary] = useState<{ label: string }[]>([]);
  const [tab, setTab] = useState<"profile" | "account">("profile");

  const [actionSummary, setActionSummary] = useState<{ label: string }[]>([]);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const tabOrder: Array<"profile" | "account"> = ["profile", "account"];
  const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});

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
    setSuccessMessage(null);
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
    setToast(null);
    setSuccessMessage("Account deletion scheduled. Your account remains active during the 31-day grace period and you can cancel before the scheduled date.");
    void refreshDeletion();
  }

  function exportCsv() {
    // Same-origin navigation sends the session cookie automatically; GET needs no CSRF token.
    window.location.href = "/api/v1/auth/me/export-csv";
    setToast("Export started.");
  }

  const features = [
    { icon: "check" as const, text: "Profile updates are audited with your identity." },
    { icon: "check" as const, text: "CSV export downloads your profile data." },
  ];

  return (
    <AuthSplit
      sideTitle="Settings & profile"
      sideIntro="Manage your profile details, export your data, or schedule account deletion."
      features={features}
    >
      {loading ? (
        <Card className="p-40">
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
        <Card>
          <div className="tabs" role="tablist" aria-label="Settings sections">
            {(["profile", "account"] as const).map((id, index) => {
              const selected = tab === id;
              return (
                <button
                  key={id}
                  ref={(el) => { tabRefs.current[id] = el; }}
                  type="button"
                  role="tab"
                  id={`sp-tab-${id}`}
                  aria-selected={selected}
                  aria-controls={`sp-panel-${id}`}
                  tabIndex={selected ? 0 : -1}
                  onClick={() => setTab(id)}
                  onKeyDown={(event) => {
                    let next: number | null = null;
                    if (event.key === "ArrowRight") next = (index + 1) % 2;
                    else if (event.key === "ArrowLeft") next = (index - 1 + 2) % 2;
                    else if (event.key === "Home") next = 0;
                    else if (event.key === "End") next = 1;
                    if (next === null) return;
                    event.preventDefault();
                    const nextId = tabOrder[next];
                    setTab(nextId);
                    tabRefs.current[nextId]?.focus();
                  }}
                >
                  {id === "profile" ? "Profile" : "Account"}
                </button>
              );
            })}
          </div>

          <div role="tabpanel" id="sp-panel-profile" aria-labelledby="sp-tab-profile" hidden={tab !== "profile"}>
            <ProfileEditForm profile={profile} onUpdated={(updated) => setProfile(updated)} />
          </div>

          <div role="tabpanel" id="sp-panel-account" aria-labelledby="sp-tab-account" hidden={tab !== "account"}>
            <ErrorSummary items={actionSummary} />
            {successMessage && (
              <div className="mb-16"><Alert variant="ok" icon="check">{successMessage}</Alert></div>
            )}

            <h3 className="fs-18 mb-12">Account summary</h3>
            <div className="kv">
              <dt>Email</dt><dd>{profile.email}</dd>
              <dt>Role</dt><dd><RoleBadge role={profile.role} /></dd>
              <dt>Status</dt><dd><StatusBadge active={profile.is_active} scheduled={deletion.scheduled} /></dd>
              <dt>Joined</dt><dd>{formatDate(profile.date_joined)}</dd>
              <dt>Last login</dt><dd>{profile.last_login ? new Date(profile.last_login).toLocaleString() : "—"}</dd>
            </div>

            <div className="div my-24" />

            <h3 className="fs-18 mb-6">Export profile data</h3>
            <p className="small mut mb-12">
              Download a CSV copy of your profile information.
            </p>
            <Button variant="sec" onClick={exportCsv}>Export profile CSV</Button>

            <div className="div my-24" />

            <h3 className="fs-18 mb-6">Delete account</h3>
            {deletion.status === "scheduled" || deletion.scheduled ? (
              <>
                <div className="mb-14">
                  <Alert variant="warn" icon="alert" title="Account deletion scheduled">
                    Your account is scheduled for deletion on <b>{formatDate(deletion.deletion_scheduled_at)}</b>
                    {deletion.days_remaining != null && (
                      <> ({deletion.days_remaining} {deletion.days_remaining === 1 ? "day" : "days"} remaining)</>
                    )}.
                    {" "}Your account stays active during this grace period, and you can cancel the deletion anytime
                    before the scheduled date.
                    {deletion.deletion_reason && (
                      <><br />Reason: {deletion.deletion_reason}</>
                    )}
                  </Alert>
                </div>
                <Button
                  variant="sec"
                  onClick={() => {
                    setActionSummary([]);
                    setCancelOpen(true);
                  }}
                >
                  Cancel deletion
                </Button>
              </>
            ) : deletion.status === "pending" ? (
              <>
                <div className="mb-14">
                  <Alert variant="info" icon="lock">
                    Verification pending — check your email.
                  </Alert>
                </div>
                <Button variant="sec" onClick={() => setDeleteOpen(true)}>Continue deletion</Button>
                {deletion.can_cancel && (
                  <Button
                    variant="sec"
                    onClick={() => {
                      setActionSummary([]);
                      setCancelOpen(true);
                    }}
                    disabled={cancelling}
                  >
                    Cancel deletion
                  </Button>
                )}
              </>
            ) : (
              <>
                <p className="small mut mb-12">
                  Deletion is scheduled 31 days after OTP confirmation. Your account remains active until
                  then, and you can cancel anytime before the scheduled date.
                </p>
                <Button variant="dng" onClick={() => setDeleteOpen(true)}>Delete account</Button>
              </>
            )}
          </div>
        </Card>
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
    </AuthSplit>
  );
}

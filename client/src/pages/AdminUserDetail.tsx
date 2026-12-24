import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import RoleShell from "../layouts/RoleShell";
import { Card, ErrorSummary, Alert, EmptyState, Skeleton } from "../components/ui/feedback";
import { Button } from "../components/ui/controls";
import Icon from "../components/ui/Icon";
import RoleBadge from "../components/common/RoleBadge";
import StatusBadge from "../components/common/StatusBadge";
import UserDetailTabs from "../components/admin/UserDetailTabs";
import UserGroupsPermissionsTab from "../components/admin/UserGroupsPermissionsTab";
import UserActivityTab from "../components/admin/UserActivityTab";
import BanDialog from "../components/admin/BanDialog";
import { navigate, usePath } from "../router";
import { api, ensureCsrf, ApiError } from "../api";

type PermissionOption = { id: number; codename: string; description: string };

type UserDetail = {
  id: number;
  email: string;
  full_name: string;
  phone: string;
  role: string;
  is_active: boolean;
  date_joined: string;
  last_login: string | null;
  deletion_scheduled_at: string | null;
  deletion_reason?: string;
  group_ids?: number[];
  direct_permission_ids?: number[];
  available_permissions?: PermissionOption[];
  headline?: string | null;
  summary?: string | null;
  city?: string | null;
  country?: string | null;
  experience_months?: number | null;
  expected_salary_paise?: number | null;
  job_status?: string | null;
  company_name?: string | null;
  contact_person?: string | null;
  contact_email?: string | null;
  phone_profile?: string | null;
  address?: string | null;
  website?: string | null;
  industry?: string | null;
  description?: string | null;
};

const EMPTY_GROUP_IDS: number[] = [];
const EMPTY_PERMISSION_IDS: number[] = [];
const EMPTY_PERMISSIONS: PermissionOption[] = [];

function formatDate(value: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

function formatDateTime(value: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function capitalize(value: string): string {
  return value ? value.charAt(0).toUpperCase() + value.slice(1) : "";
}

export default function AdminUserDetail() {
  const path = usePath();
  const match = path.match(/\/admin\/users\/(\d+)/);
  const userId = match ? parseInt(match[1], 10) : null;
  const isActivityPath = /\/activity$/.test(path);

  const [user, setUser] = useState<UserDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [summary, setSummary] = useState<{ label: string; fieldId?: string }[]>([]);
  const [activeTab, setActiveTab] = useState<string>(isActivityPath ? "activity" : "profile");
  const [pendingAction, setPendingAction] = useState<"deletion" | null>(null);
  const [dialogAction, setDialogAction] = useState<"ban" | "reactivate" | null>(null);
  const [dialogBusy, setDialogBusy] = useState(false);
  const [dialogError, setDialogError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const requestSeq = useRef(0);

  // Keep the active tab synced with the URL so browser back/forward works.
  useEffect(() => {
    if (isActivityPath) {
      // eslint-disable-next-line react/set-state-in-effect
      setActiveTab("activity");
    } else {
      setActiveTab((prev) => (prev === "activity" ? "profile" : prev));
    }
  }, [isActivityPath]);

  const fetchUser = useCallback(async (options?: { silent?: boolean }) => {
    if (!userId) return;
    const silent = options?.silent === true;
    const seq = ++requestSeq.current;
    if (!silent) {
      setLoading(true);
      setUser(null);
    }
    setSummary([]);
    try {
      const data = await api<UserDetail>(`/admin/users/${userId}`);
      if (seq !== requestSeq.current) return;
      setUser(data);
    } catch (err) {
      if (seq !== requestSeq.current) return;
      if (err instanceof ApiError && err.status === 404 && !silent) {
        // Leave summary empty so the not-found EmptyState renders.
      } else if (err instanceof ApiError) {
        setSummary([{ label: err.message }]);
      } else {
        setSummary([{ label: "Couldn't load user profile. Please try again." }]);
      }
    } finally {
      if (seq === requestSeq.current && !silent) setLoading(false);
    }
  }, [userId]);

  // eslint-disable-next-line react/set-state-in-effect
  useEffect(() => { void fetchUser(); }, [fetchUser]);

  const formattedSalary = (paise: number | null) => {
    if (!paise) return "—";
    const rupees = (paise / 100).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return `₹${rupees}`;
  };

  function handleTabChange(id: string) {
    setActiveTab(id);
    if (!userId) return;
    const base = `/app/admin/users/${userId}`;
    if (id === "activity") {
      if (!isActivityPath) navigate(`${base}/activity`);
    } else if (isActivityPath) {
      navigate(base);
    }
  }

  function openDialog(action: "ban" | "reactivate") {
    setDialogError(null);
    setDialogAction(action);
  }

  function closeDialog() {
    if (dialogBusy) return;
    setDialogAction(null);
    setDialogError(null);
  }

  async function handleDialogConfirm(reason: string) {
    if (!user || !dialogAction) return;
    const action = dialogAction;
    setDialogBusy(true);
    setDialogError(null);
    setSummary([]);
    try {
      await ensureCsrf();
      if (action === "ban") {
        await api(`/admin/users/${user.id}/ban`, { method: "PATCH", body: JSON.stringify({ reason }) });
        setToast("User banned.");
      } else {
        await api(`/admin/users/${user.id}/reactivate`, { method: "PATCH" });
        setToast("User reactivated.");
      }
      setDialogAction(null);
      setDialogError(null);
      void fetchUser({ silent: true });
    } catch (err) {
      setDialogError(
        err instanceof ApiError
          ? err.message
          : action === "ban"
            ? "Couldn't ban user. Please try again."
            : "Couldn't reactivate user. Please try again.",
      );
    } finally {
      setDialogBusy(false);
    }
  }

  async function requestDeletion() {
    if (!userId || pendingAction === "deletion") return;
    setPendingAction("deletion");
    setSummary([]);
    try {
      await ensureCsrf();
      await api(`/admin/users/${userId}/deletion-request`, { method: "POST", body: JSON.stringify({ reason: "" }) });
      setToast("Deletion request submitted.");
      void fetchUser({ silent: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setSummary([{ label: err.message }]);
      } else {
        setSummary([{ label: "Couldn't submit the deletion request. Please try again." }]);
      }
    } finally {
      setPendingAction(null);
    }
  }

  function exportCsv() {
    if (!userId) return;
    // Same-origin navigation sends the session cookie automatically; GET needs no CSRF token.
    window.location.href = `/api/v1/admin/users/${userId}/export-csv`;
  }

  if (!userId) {
    return (
      <RoleShell area="superadmin" title="User profile">
        <div className="pagehead"><div><h2>User profile</h2></div></div>
        <Card><ErrorSummary items={[{ label: "Invalid user." }]} /></Card>
      </RoleShell>
    );
  }

  if (loading) {
    return (
      <RoleShell area="superadmin" title="User profile">
        <div className="pagehead"><div><h2>User profile</h2></div></div>
        <Card style={{ padding: 40 }}><Skeleton lines={4} blockHeight={240} /></Card>
      </RoleShell>
    );
  }

  if (!user) {
    return (
      <RoleShell area="superadmin" title="User profile">
        <div className="pagehead"><div><h2>User profile</h2></div></div>
        <Card>
          {summary.length > 0 ? (
            <>
              <ErrorSummary items={summary} />
              <div className="row">
                <Button variant="pri" onClick={() => void fetchUser()}>Retry</Button>
                <Button variant="sec" href="/app/admin/users">Back to users</Button>
              </div>
            </>
          ) : (
            <EmptyState
              icon="user"
              title="User not found"
              action={<Button variant="sec" href="/app/admin/users">Back to users</Button>}
            >
              <p className="small mut">This user may have been removed or the link is incorrect.</p>
            </EmptyState>
          )}
        </Card>
      </RoleShell>
    );
  }

  const roleSpecific: { label: string; value: string }[] = [];
  if (user.role === "employee") {
    if (user.headline) roleSpecific.push({ label: "Headline", value: user.headline });
    if (user.summary) roleSpecific.push({ label: "Summary", value: user.summary });
    if (user.city) roleSpecific.push({ label: "City", value: user.city });
    if (user.country) roleSpecific.push({ label: "Country", value: user.country });
    if (user.experience_months !== null && user.experience_months !== undefined) roleSpecific.push({ label: "Experience", value: `${user.experience_months} months` });
    if (user.expected_salary_paise !== null && user.expected_salary_paise !== undefined) roleSpecific.push({ label: "Expected salary", value: formattedSalary(user.expected_salary_paise) });
    if (user.job_status) roleSpecific.push({ label: "Job status", value: user.job_status });
  } else if (user.role === "employer") {
    if (user.company_name) roleSpecific.push({ label: "Company", value: user.company_name });
    if (user.contact_person) roleSpecific.push({ label: "Contact person", value: user.contact_person });
    if (user.contact_email) roleSpecific.push({ label: "Contact email", value: user.contact_email });
    if (user.phone_profile) roleSpecific.push({ label: "Phone", value: user.phone_profile });
    if (user.address) roleSpecific.push({ label: "Address", value: user.address });
    if (user.website) roleSpecific.push({ label: "Website", value: user.website });
    if (user.industry) roleSpecific.push({ label: "Industry", value: user.industry });
    if (user.description) roleSpecific.push({ label: "Description", value: user.description });
  }

  const scheduled = Boolean(user.deletion_scheduled_at);

  const profileTab = (
    <Card>
      <h3 style={{ fontSize: 17, marginBottom: 12 }}>Profile</h3>
      <div className="kv" style={{ marginBottom: 16 }}>
        <dt>Email</dt><dd>{user.email}</dd>
        <dt>Full name</dt><dd>{user.full_name}</dd>
        <dt>Phone</dt><dd>{user.phone || "—"}</dd>
        <dt>Role</dt><dd>{capitalize(user.role)}</dd>
        <dt>Status</dt><dd><StatusBadge active={user.is_active} scheduled={scheduled} /></dd>
        <dt>Joined</dt><dd>{formatDate(user.date_joined)}</dd>
        <dt>Last login</dt><dd>{formatDateTime(user.last_login)}</dd>
      </div>
      {roleSpecific.length > 0 && (
        <>
          <h3 style={{ fontSize: 17, marginBottom: 12 }}>{capitalize(user.role)} details</h3>
          <div className="kv" style={{ marginBottom: 16 }}>
            {roleSpecific.map((f, i) => (
              <Fragment key={i}>
                <dt>{f.label}</dt>
                <dd>{f.value}</dd>
              </Fragment>
            ))}
          </div>
        </>
      )}
    </Card>
  );

  return (
    <RoleShell area="superadmin" title="User profile">
      <div className="pagehead">
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          <Button variant="ghost" href="/app/admin/users"><Icon name="chev" size="sm" style={{ transform: "rotate(-90deg)" }} /> Back to users</Button>
        </div>
        <div>
          <h2>{user.full_name}</h2>
          <div className="cap" style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", marginTop: 4 }}>
            <span>{user.email}</span>
            <RoleBadge role={user.role} />
            <StatusBadge active={user.is_active} scheduled={scheduled} />
          </div>
        </div>
      </div>

      <ErrorSummary items={summary} />
      {toast && <Alert variant="ok" icon="check" style={{ marginBottom: 16 }}>{toast}</Alert>}
      {user.deletion_scheduled_at && (
        <Alert variant="warn" icon="alert" title="Account deletion scheduled." style={{ marginBottom: 16 }}>
          Scheduled for {formatDateTime(user.deletion_scheduled_at)}.
          {user.deletion_reason ? ` Reason: ${user.deletion_reason}` : ""}
        </Alert>
      )}

      <Card style={{ marginBottom: 16 }}>
        <h3 style={{ fontSize: 17, marginBottom: 12 }}>Actions</h3>
        <div className="row" style={{ gap: 10 }}>
          {user.is_active ? (
            <Button variant="dng" onClick={() => openDialog("ban")}>Ban user</Button>
          ) : (
            <Button variant="pri" onClick={() => openDialog("reactivate")}>Reactivate user</Button>
          )}
          <Button variant="sec" onClick={exportCsv}>Export CSV</Button>
          <Button variant="sec" disabled={pendingAction === "deletion"} onClick={() => void requestDeletion()}>
            {pendingAction === "deletion" ? "Submitting…" : "Request deletion"}
          </Button>
        </div>
      </Card>

      <UserDetailTabs
        tabs={[
          { id: "profile", label: "Profile", content: profileTab },
          {
            id: "access",
            label: "Groups & Permissions",
            content: (
              <UserGroupsPermissionsTab
                userId={user.id}
                groupIds={user.group_ids ?? EMPTY_GROUP_IDS}
                directPermissionIds={user.direct_permission_ids ?? EMPTY_PERMISSION_IDS}
                availablePermissions={user.available_permissions ?? EMPTY_PERMISSIONS}
                onSaved={() => void fetchUser({ silent: true })}
              />
            ),
          },
          { id: "activity", label: "Activity", content: <UserActivityTab userId={user.id} /> },
        ]}
        active={activeTab}
        onChange={handleTabChange}
      />

      <BanDialog
        open={dialogAction !== null}
        action={dialogAction ?? "ban"}
        userName={user.full_name}
        busy={dialogBusy}
        error={dialogError}
        onConfirm={(reason) => void handleDialogConfirm(reason)}
        onCancel={closeDialog}
      />
    </RoleShell>
  );
}

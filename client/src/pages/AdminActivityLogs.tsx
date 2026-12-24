import { useCallback, useEffect, useState } from "react";
import RoleShell from "../layouts/RoleShell";
import { Card, ErrorSummary, EmptyState, Skeleton } from "../components/ui/feedback";
import { Button } from "../components/ui/controls";
import Icon from "../components/ui/Icon";
import { api, ApiError } from "../api";

type AuditLogItem = {
  id: number;
  action_code: string;
  actor_id: number | null;
  target_type: string | null;
  target_id: string | number | null;
  metadata: Record<string, unknown>;
  created_at: string;
};

type AuditLogsResponse = {
  count: number;
  results: AuditLogItem[];
};

type AdminUserRow = {
  id: number;
  email: string;
  full_name: string;
};

type UserById = Record<number, { full_name: string; email: string }>;

const TARGET_LABELS: Record<string, string> = {
  user: "User",
  group: "Group",
  employer: "Employer",
  email_otp: "Email OTP",
  subadmin_invitation: "Subadmin invitation",
};

const targetTypeLabel = (targetType: string | null): string => {
  if (!targetType) return "—";
  return TARGET_LABELS[targetType] ?? targetType;
};

const formatMetadata = (md: Record<string, unknown> | null | undefined): string => {
  if (!md || Object.keys(md).length === 0) return "—";
  return Object.entries(md)
    .map(([key, value]) => {
      const text =
        typeof value === "string" || typeof value === "number" || typeof value === "boolean"
          ? String(value)
          : JSON.stringify(value);
      return `${key}: ${text}`;
    })
    .join(" · ");
};

const loadErrorLabel = (err: unknown): string => {
  return err instanceof ApiError ? err.message : "Couldn't load the audit log. Please try again.";
};

export default function AdminActivityLogs() {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [summary, setSummary] = useState<{ label: string; fieldId?: string }[]>([]);
  const [page, setPage] = useState(1);
  const PAGE_SIZE = 20;
  const [total, setTotal] = useState(0);
  const [userById, setUserById] = useState<UserById>({});

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    setSummary([]);
    try {
      const params = new URLSearchParams();
      params.set("page", String(page));
      params.set("page_size", String(PAGE_SIZE));
      const [logsResult, usersResult] = await Promise.allSettled([
        api<AuditLogsResponse>(`/admin/audit-logs?${params.toString()}`),
        api<AdminUserRow[]>(`/admin/users`),
      ]);
      if (logsResult.status === "fulfilled") {
        setLogs(logsResult.value.results);
        setTotal(logsResult.value.count);
      } else {
        setSummary([{ label: loadErrorLabel(logsResult.reason) }]);
      }
      if (usersResult.status === "fulfilled" && Array.isArray(usersResult.value)) {
        const map: UserById = {};
        for (const u of usersResult.value) {
          if (u && typeof u.id === "number") {
            map[u.id] = { full_name: u.full_name, email: u.email };
          }
        }
        setUserById(map);
      } else {
        setUserById({});
      }
    } catch (err) {
      setSummary([{ label: loadErrorLabel(err) }]);
    } finally {
      setLoading(false);
    }
  }, [page]);

  // eslint-disable-next-line react/set-state-in-effect
  useEffect(() => { void fetchLogs(); }, [fetchLogs]);

  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));

  const actorLabel = (a: AuditLogItem): string => {
    if (a.actor_id == null) return "System";
    const user = userById[a.actor_id];
    if (user && user.full_name) return user.full_name;
    return `User #${a.actor_id}`;
  };

  const formattedDate = (value: string) => {
    try { return new Date(value).toLocaleString(undefined, { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }); } catch { return value; }
  };

  return (
    <RoleShell area="superadmin" title="Audit log">
      <div className="pagehead">
        <div>
          <h2>Audit log</h2>
          <p className="sub">System audit trail of administrator actions and account changes.</p>
        </div>
      </div>
      <Card>
        <ErrorSummary items={summary} />
        {loading ? (
          <div style={{ padding: 24 }}><Skeleton lines={3} blockHeight={200} /></div>
        ) : logs.length === 0 ? (
          <EmptyState icon="shield" title="No audit log entries">
            <p className="small mut">No audit log entries match the current filter.</p>
          </EmptyState>
        ) : (
          <>
            <div className="tblwrap">
              <table>
                <thead>
                  <tr>
                    <th>Action</th>
                    <th>Actor</th>
                    <th>Target</th>
                    <th>Metadata</th>
                    <th>Created at</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((a) => (
                    <tr key={a.id}>
                      <td>
                        <span className="trunc" style={{ maxWidth: 160 }}>{a.action_code}</span>
                      </td>
                      <td>{actorLabel(a)}</td>
                      <td>
                        <span className="trunc" style={{ maxWidth: 160 }}>{targetTypeLabel(a.target_type)}</span>
                        {a.target_id != null ? <span className="cap" style={{ marginLeft: 6 }}>#{a.target_id}</span> : null}
                      </td>
                      <td>
                        <span className="trunc" style={{ maxWidth: 200 }}>{formatMetadata(a.metadata)}</span>
                      </td>
                      <td>{formattedDate(a.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="tbl-cap">
              <span>{total} entries</span>
              <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
                <Button variant="sec" sm disabled={page === 1} onClick={() => setPage(page - 1)}><Icon name="chev" size="sm" style={{ transform: "rotate(-90deg)" }} /> Prev</Button>
                <span className="cap">Page {page} of {pageCount}</span>
                <Button variant="sec" sm disabled={page === pageCount} onClick={() => setPage(page + 1)}>Next <Icon name="chev" size="sm" style={{ transform: "rotate(90deg)" }} /></Button>
              </div>
            </div>
          </>
        )}
      </Card>
    </RoleShell>
  );
}

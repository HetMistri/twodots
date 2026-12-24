import { useCallback, useEffect, useRef, useState } from "react";
import RoleShell from "../layouts/RoleShell";
import { useAuth } from "../auth";
import { Card, ErrorSummary, Alert, EmptyState, Skeleton, Badge, Toast } from "../components/ui/feedback";
import { Button, Field, Input, Select } from "../components/ui/controls";
import Icon from "../components/ui/Icon";
import { api, ApiError } from "../api";

type UserRow = {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  last_login: string | null;
  date_joined: string;
  headline: string | null;
  company_name: string | null;
};

const srOnly: React.CSSProperties = {
  position: "absolute", width: 1, height: 1, padding: 0, margin: -1,
  overflow: "hidden", clip: "rect(0, 0, 0, 0)", whiteSpace: "nowrap", border: 0,
};

export default function AdminUsers() {
  const { user } = useAuth();
  const [users, setUsers] = useState<UserRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [hasLoaded, setHasLoaded] = useState(false);
  const [summary, setSummary] = useState<{ label: string; fieldId?: string }[]>([]);
  const [refetchError, setRefetchError] = useState<string | null>(null);
  const [roleFilter, setRoleFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [pending, setPending] = useState<{ id: number; action: "ban" | "reactivate" } | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const reqIdRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);
  const hasLoadedRef = useRef(false);

  // Debounce search by 300ms into the value that drives fetching; the input
  // itself stays immediate (and outside any skeleton swap) so focus/caret hold.
  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search), 300);
    return () => clearTimeout(t);
  }, [search]);

  const fetchUsers = useCallback(async () => {
    const reqId = ++reqIdRef.current;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    const isFirstLoad = !hasLoadedRef.current;
    setLoading(true);
    if (isFirstLoad) setSummary([]);
    setRefetchError(null);
    try {
      const params = new URLSearchParams();
      if (roleFilter !== "all") params.set("role", roleFilter);
      if (debouncedSearch.trim()) params.set("search", debouncedSearch.trim());
      const data = await api<UserRow[]>(`/admin/users?${params.toString()}`, { signal: controller.signal });
      if (reqId !== reqIdRef.current || controller.signal.aborted) return;
      setUsers(data);
      hasLoadedRef.current = true;
      setHasLoaded(true);
      setSummary([]);
    } catch (err) {
      if (reqId !== reqIdRef.current || controller.signal.aborted) return;
      const message = err instanceof ApiError ? err.message : "Couldn't load users. Please try again.";
      if (isFirstLoad) {
        setSummary([{ label: message }]);
      } else {
        // Refetch failed: keep previous rows, surface inline (no focus steal).
        setRefetchError(message);
      }
    } finally {
      if (reqId === reqIdRef.current) setLoading(false);
    }
  }, [roleFilter, debouncedSearch]);

  // eslint-disable-next-line react/set-state-in-effect
  useEffect(() => {
    void fetchUsers();
    return () => { abortRef.current?.abort(); };
  }, [fetchUsers]);

  async function act(id: number, activate: boolean) {
    setPending({ id, action: activate ? "reactivate" : "ban" });
    setSummary([]);
    try {
      await api(`/admin/users/${id}/${activate ? "reactivate" : "ban"}`, { method: "PATCH" });
      setToast(activate ? "User reactivated." : "User banned.");
      setPending(null);
      void fetchUsers();
    } catch (err) {
      setPending(null);
      if (err instanceof ApiError) {
        setSummary([{ label: err.message }]);
      } else {
        setSummary([{ label: "Couldn't complete the action. Please try again." }]);
      }
    }
  }

  const joined = (value: string | null) => {
    if (!value) return "—";
    try { return new Date(value).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }); } catch { return "—"; }
  };

  const initials = (name: string) => name.trim().split(/\s+/).filter(Boolean).map((w) => w[0]?.toUpperCase()).join("") || "?";

  return (
    <RoleShell area={user?.role ?? "subadmin"} title="Users">
      <div className="pagehead">
        <div>
          <h2>User management</h2>
          <p className="sub">View and manage employee, employer and administrator accounts.</p>
        </div>
      </div>
      <Card>
        <div role="status" aria-live="polite" style={srOnly}>
          {loading && hasLoaded
            ? "Updating results…"
            : refetchError
              ? "Couldn't update users. Showing previous results."
              : hasLoaded
                ? `${users.length} ${users.length === 1 ? "user" : "users"} found`
                : ""}
        </div>
        {toast && <Toast message={toast} onClose={() => setToast(null)} />}
        <div className="frow mb-16 gap-12">
          <Field id="au-role" label="Role">
            <Select id="au-role" value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)}>
              <option value="all">All roles</option>
              <option value="employee">Employee</option>
              <option value="employer">Employer</option>
              <option value="subadmin">Subadmin</option>
              <option value="superadmin">Superadmin</option>
            </Select>
          </Field>
          <Field id="au-search" label="Search by name or email">
            <Input id="au-search" type="search" value={search} onChange={(e) => setSearch(e.target.value)} />
          </Field>
        </div>
        <div className="au-result">
          {summary.length > 0 && (
            <div className="au-errslot">
              <ErrorSummary items={summary} />
              {!hasLoaded && summary.length > 0 && !loading && (
                <div className="mb-16">
                  <Button variant="sec" disabled={loading} onClick={() => void fetchUsers()}>Retry</Button>
                </div>
              )}
            </div>
          )}
        {loading && !hasLoaded ? (
          <Skeleton lines={3} blockHeight={200} />
        ) : !hasLoaded ? null : users.length === 0 ? (
          (roleFilter !== "all" || debouncedSearch.trim()) ? (
            <EmptyState
              icon="users"
              title="No users match"
              action={
                <Button
                  variant="sec"
                  onClick={() => { setSearch(""); setDebouncedSearch(""); setRoleFilter("all"); }}
                >
                  Clear search and filters
                </Button>
              }
            >
              <p className="small mut">Try adjusting the role filter or search term.</p>
            </EmptyState>
          ) : (
            <EmptyState
              icon="users"
              title="No users yet"
            >
              <p className="small mut">Users will appear here once they register.</p>
            </EmptyState>
          )
        ) : (
          <div aria-busy={loading || undefined} className="flex-col flex-1 min-h-0">
            {refetchError && (
              <div className="flex-none mb-16">
                <Alert variant="err" icon="alert" title="Couldn't update users. Showing previous results.">
                  {refetchError}{" "}
                  <Button variant="sec" sm disabled={loading} onClick={() => void fetchUsers()}>Retry</Button>
                </Alert>
              </div>
            )}
          <div className="tblwrap">
            <table>
              <thead>
                <tr>
                  <th>User</th>
                  <th>Role</th>
                  <th>Company / Category</th>
                  <th>Joined</th>
                  <th>Status</th>
                  <th className="r">Action</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => {
                  const isPending = pending?.id === u.id;
                  const companyOrCategory = u.company_name || u.headline || "—";
                  return (
                    <tr key={u.id}>
                      <td>
                        <div className="avrow">
                          <span className="minia">{initials(u.full_name)}</span>
                          <div className="trunc">
                            <b style={{ color: "var(--ink-900)" }}>{u.full_name}</b>
                            <p className="cap">{u.email}</p>
                          </div>
                        </div>
                      </td>
                      <td><Badge variant={u.role === "superadmin" ? "brand" : u.role === "subadmin" ? "info" : u.role === "employer" ? "ok" : "neu"}>{u.role.charAt(0).toUpperCase() + u.role.slice(1)}</Badge></td>
                      <td className="trunc maxw-220">{companyOrCategory}</td>
                      <td>{joined(u.date_joined)}</td>
                      <td><Badge variant={u.is_active ? "ok" : "err"}>{u.is_active ? "Active" : "Disabled"}</Badge></td>
                      <td className="r">
                        <Button variant="ghost" sm href={`/app/admin/users/${u.id}`}><Icon name="user" size="sm" /></Button>
                        {isPending ? (
                          <Button variant="sec" sm disabled>{pending.action === "ban" ? "Banning…" : "Reactivating…"}</Button>
                        ) : u.is_active ? (
                          <Button variant="dng" sm onClick={() => act(u.id, false)}>Ban</Button>
                        ) : (
                          <Button variant="pri" sm onClick={() => act(u.id, true)}>Reactivate</Button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          </div>
        )}
        </div>
      </Card>
    </RoleShell>
  );
}

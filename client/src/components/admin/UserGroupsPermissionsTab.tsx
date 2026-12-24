import { useCallback, useEffect, useState } from "react";
import { Alert, Card, EmptyState, ErrorSummary, Skeleton } from "../ui/feedback";
import { Button, Checkbox } from "../ui/controls";
import { api, ensureCsrf, ApiError } from "../../api";

type Group = { id: number; name: string; codenames: string[] };
type PermissionOption = { id: number; codename: string; description: string };
type Feedback = { kind: "ok" | "err"; message: string };

function sameIds(a: number[], b: number[]): boolean {
  if (a.length !== b.length) return false;
  const set = new Set(a);
  return b.every((id) => set.has(id));
}

function toggleId(list: number[], id: number, checked: boolean): number[] {
  if (checked) return list.includes(id) ? list : [...list, id];
  return list.filter((x) => x !== id);
}

export default function UserGroupsPermissionsTab({
  userId,
  groupIds,
  directPermissionIds,
  availablePermissions,
  onSaved,
}: {
  userId: number;
  groupIds: number[];
  directPermissionIds: number[];
  availablePermissions: PermissionOption[];
  onSaved?: () => void;
}) {
  const [groups, setGroups] = useState<Group[]>([]);
  const [groupsLoading, setGroupsLoading] = useState(true);
  const [groupsLoadError, setGroupsLoadError] = useState<string | null>(null);
  const [selectedGroupIds, setSelectedGroupIds] = useState<number[]>(() => [...groupIds]);
  const [groupsSaving, setGroupsSaving] = useState(false);
  const [groupsFeedback, setGroupsFeedback] = useState<Feedback | null>(null);

  const [selectedPermissionIds, setSelectedPermissionIds] = useState<number[]>(() => [...directPermissionIds]);
  const [permissionsSaving, setPermissionsSaving] = useState(false);
  const [permissionsFeedback, setPermissionsFeedback] = useState<Feedback | null>(null);

  // Resync local selections when the authoritative server data changes.
  useEffect(() => {
    // eslint-disable-next-line react/set-state-in-effect
    setSelectedGroupIds((prev) => (sameIds(prev, groupIds) ? prev : [...groupIds]));
  }, [groupIds, userId]);

  useEffect(() => {
    // eslint-disable-next-line react/set-state-in-effect
    setSelectedPermissionIds((prev) => (sameIds(prev, directPermissionIds) ? prev : [...directPermissionIds]));
  }, [directPermissionIds, userId]);

  useEffect(() => {
    // eslint-disable-next-line react/set-state-in-effect
    setGroupsFeedback(null);
    // eslint-disable-next-line react/set-state-in-effect
    setPermissionsFeedback(null);
  }, [userId]);

  const fetchGroups = useCallback(async () => {
    setGroupsLoading(true);
    setGroupsLoadError(null);
    try {
      const data = await api<Group[]>("/admin/groups");
      setGroups(Array.isArray(data) ? data : []);
    } catch (err) {
      setGroupsLoadError(err instanceof ApiError ? err.message : "Couldn't load permission groups. Please try again.");
    } finally {
      setGroupsLoading(false);
    }
  }, []);

  // eslint-disable-next-line react/set-state-in-effect
  useEffect(() => { void fetchGroups(); }, [fetchGroups]);

  const groupsDirty = !sameIds(selectedGroupIds, groupIds);
  const permissionsDirty = !sameIds(selectedPermissionIds, directPermissionIds);

  async function saveGroups() {
    if (groupsSaving || permissionsSaving || !groupsDirty) return;
    setGroupsSaving(true);
    setGroupsFeedback(null);
    try {
      await ensureCsrf();
      await api(`/admin/users/${userId}/groups`, {
        method: "PATCH",
        body: JSON.stringify({ group_ids: selectedGroupIds }),
      });
      setGroupsFeedback({ kind: "ok", message: "Groups updated." });
      onSaved?.();
    } catch (err) {
      setGroupsFeedback({
        kind: "err",
        message: err instanceof ApiError ? err.message : "Couldn't update groups. Please try again.",
      });
    } finally {
      setGroupsSaving(false);
    }
  }

  async function savePermissions() {
    if (permissionsSaving || groupsSaving || !permissionsDirty) return;
    setPermissionsSaving(true);
    setPermissionsFeedback(null);
    try {
      await ensureCsrf();
      await api(`/admin/users/${userId}/permissions`, {
        method: "PATCH",
        body: JSON.stringify({ permission_ids: selectedPermissionIds }),
      });
      setPermissionsFeedback({ kind: "ok", message: "Permissions updated." });
      onSaved?.();
    } catch (err) {
      setPermissionsFeedback({
        kind: "err",
        message: err instanceof ApiError ? err.message : "Couldn't update permissions. Please try again.",
      });
    } finally {
      setPermissionsSaving(false);
    }
  }

  return (
    <div className="stack">
      <Card>
        <h3 style={{ fontSize: 17, marginBottom: 4 }}>Permission groups</h3>
        <p className="small mut" style={{ marginBottom: 12 }}>
          Assign Django permission groups to this user. The selected groups replace existing group membership.
        </p>
        {groupsFeedback && (
          groupsFeedback.kind === "ok" ? (
            <Alert variant="ok" icon="check" style={{ marginBottom: 12 }}>{groupsFeedback.message}</Alert>
          ) : (
            <ErrorSummary items={[{ label: groupsFeedback.message }]} />
          )
        )}
        {groupsLoading ? (
          <div style={{ padding: 16 }}><Skeleton lines={2} blockHeight={100} /></div>
        ) : groupsLoadError ? (
          <>
            <ErrorSummary items={[{ label: groupsLoadError }]} />
            <div className="row">
              <Button variant="sec" onClick={() => void fetchGroups()}>Retry</Button>
            </div>
          </>
        ) : groups.length === 0 ? (
          <EmptyState icon="set" title="No permission groups">
            <p className="small mut">No groups are available to assign.</p>
          </EmptyState>
        ) : (
          <div className="grid g2" style={{ gap: 10 }}>
            {groups.map((g) => (
              <Checkbox
                key={g.id}
                id={`ag-group-${g.id}`}
                checked={selectedGroupIds.includes(g.id)}
                onChange={(e) => {
                  const checked = e.target.checked;
                  setSelectedGroupIds((prev) => toggleId(prev, g.id, checked));
                }}
                disabled={groupsSaving}
              >
                <div>
                  <b>{g.name}</b>
                  <p className="cap" style={{ marginTop: 2 }}>
                    {g.codenames.length > 0 ? g.codenames.join(", ") : "No permissions"}
                  </p>
                </div>
              </Checkbox>
            ))}
          </div>
        )}
        <div className="row" style={{ marginTop: 12 }}>
          <Button
            variant="sec"
            disabled={!groupsDirty || groupsSaving || permissionsSaving}
            onClick={() => void saveGroups()}
          >
            {groupsSaving ? "Saving…" : "Save groups"}
          </Button>
        </div>
      </Card>

      <Card>
        <h3 style={{ fontSize: 17, marginBottom: 4 }}>Direct permissions</h3>
        <p className="small mut" style={{ marginBottom: 12 }}>
          Grant individual permissions beyond group membership. The selected permissions replace existing direct permissions.
        </p>
        {permissionsFeedback && (
          permissionsFeedback.kind === "ok" ? (
            <Alert variant="ok" icon="check" style={{ marginBottom: 12 }}>{permissionsFeedback.message}</Alert>
          ) : (
            <ErrorSummary items={[{ label: permissionsFeedback.message }]} />
          )
        )}
        {availablePermissions.length === 0 ? (
          <EmptyState icon="key" title="No direct permissions available">
            <p className="small mut">There are no grantable permissions in the catalogue.</p>
          </EmptyState>
        ) : (
          <div className="grid g2" style={{ gap: 10 }}>
            {availablePermissions.map((p) => (
              <Checkbox
                key={p.id}
                id={`ag-perm-${p.id}`}
                checked={selectedPermissionIds.includes(p.id)}
                onChange={(e) => {
                  const checked = e.target.checked;
                  setSelectedPermissionIds((prev) => toggleId(prev, p.id, checked));
                }}
                disabled={permissionsSaving}
              >
                <div>
                  <b>{p.codename}</b>
                  <p className="cap" style={{ marginTop: 2 }}>{p.description || "No description"}</p>
                </div>
              </Checkbox>
            ))}
          </div>
        )}
        <div className="row" style={{ marginTop: 12 }}>
          <Button
            variant="sec"
            disabled={!permissionsDirty || permissionsSaving || groupsSaving}
            onClick={() => void savePermissions()}
          >
            {permissionsSaving ? "Saving…" : "Save permissions"}
          </Button>
        </div>
      </Card>
    </div>
  );
}

import { useEffect, useState } from "react";
import { EmptyState, ErrorSummary, Skeleton } from "../ui/feedback";
import { Button } from "../ui/controls";
import Icon from "../ui/Icon";
import { api, ApiError } from "../../api";

const PAGE_SIZE = 20;

type ActivityItem = {
  id: number;
  action_code: string;
  actor_id: number | null;
  target_type: string | null;
  target_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
};

type ActivityResponse = {
  count: number;
  results: ActivityItem[];
};

type Cursor = { userId: number; page: number };

function formatDateTime(value: string): string {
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

function formatMetadata(metadata: Record<string, unknown> | null | undefined): string {
  try {
    return JSON.stringify(metadata ?? {}) ?? "{}";
  } catch {
    return "{}";
  }
}

export default function UserActivityTab({ userId }: { userId: number }) {
  const [cursor, setCursor] = useState<Cursor>({ userId, page: 1 });
  const page = cursor.userId === userId ? cursor.page : 1;
  const [items, setItems] = useState<ActivityItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  // Reset to page 1 when the user changes.
  useEffect(() => {
    // eslint-disable-next-line react/set-state-in-effect
    setCursor((prev) => (prev.userId === userId ? prev : { userId, page: 1 }));
  }, [userId]);

  useEffect(() => {
    let cancelled = false;
    // eslint-disable-next-line react/set-state-in-effect
    setLoading(true);
    // eslint-disable-next-line react/set-state-in-effect
    setError(null);
    (async () => {
      try {
        const data = await api<ActivityResponse>(
          `/admin/users/${userId}/activity?page=${page}&page_size=${PAGE_SIZE}`,
        );
        if (cancelled) return;
        const count = typeof data?.count === "number" ? data.count : 0;
        const results = Array.isArray(data?.results) ? data.results : [];
        const maxPage = Math.max(1, Math.ceil(count / PAGE_SIZE));
        if (page > maxPage) {
          // Page became out of range after a refetch; clamp to the last valid page.
          setItems([]);
          setTotal(count);
          setCursor({ userId, page: maxPage });
          return;
        }
        setItems(results);
        setTotal(count);
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof ApiError ? err.message : "Couldn't load user activity. Please try again.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [userId, page, reloadTick]);

  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));

  function goTo(target: number) {
    const bounded = Math.min(Math.max(1, target), pageCount);
    if (bounded === page) return;
    setCursor({ userId, page: bounded });
  }

  if (loading || cursor.userId !== userId) {
    return (
      <div style={{ padding: 16 }}>
        <Skeleton lines={3} blockHeight={160} />
      </div>
    );
  }

  if (error) {
    return (
      <>
        <ErrorSummary items={[{ label: error }]} />
        <div className="row">
          <Button variant="sec" onClick={() => setReloadTick((t) => t + 1)}>Retry</Button>
        </div>
      </>
    );
  }

  if (items.length === 0) {
    return (
      <EmptyState icon="shield" title="No activity yet">
        <p className="small mut">Actions performed by this user will appear here.</p>
      </EmptyState>
    );
  }

  return (
    <>
      <div className="tblwrap">
        <table>
          <thead>
            <tr>
              <th>When</th>
              <th>Action</th>
              <th>Target</th>
              <th>Metadata</th>
            </tr>
          </thead>
          <tbody>
            {items.map((a) => (
              <tr key={a.id}>
                <td className="nowrap">{formatDateTime(a.created_at)}</td>
                <td>
                  <span className="trunc" style={{ maxWidth: 180 }}>{a.action_code}</span>
                </td>
                <td>
                  <span className="trunc" style={{ maxWidth: 140 }}>{a.target_type || "—"}</span>
                  {a.target_id != null && (
                    <span className="cap" style={{ marginLeft: 6 }}>#{a.target_id}</span>
                  )}
                </td>
                <td>
                  <span className="trunc" style={{ maxWidth: 220 }}>{formatMetadata(a.metadata)}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="tbl-cap">
        <span>{total} {total === 1 ? "entry" : "entries"}</span>
        {total > PAGE_SIZE && (
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <Button variant="sec" sm disabled={page <= 1} onClick={() => goTo(page - 1)}>
              <Icon name="chev" size="sm" style={{ transform: "rotate(-90deg)" }} /> Prev
            </Button>
            <span className="cap">Page {page} of {pageCount}</span>
            <Button variant="sec" sm disabled={page >= pageCount} onClick={() => goTo(page + 1)}>
              Next <Icon name="chev" size="sm" style={{ transform: "rotate(90deg)" }} />
            </Button>
          </div>
        )}
      </div>
    </>
  );
}

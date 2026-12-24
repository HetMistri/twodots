import { Badge } from "../ui/feedback";

export function StatusBadge({ active, scheduled }: { active: boolean; scheduled?: boolean }) {
  if (scheduled) return <Badge variant="warn" dot>Deletion scheduled</Badge>;
  if (active) return <Badge variant="ok" dot>Active</Badge>;
  return <Badge variant="err" dot>Disabled</Badge>;
}

export default StatusBadge;

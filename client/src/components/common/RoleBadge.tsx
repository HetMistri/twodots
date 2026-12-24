import { Badge } from "../ui/feedback";

type BadgeVariant = "ok" | "warn" | "err" | "info" | "neu" | "brand";

const ROLE_BADGES: Record<string, { variant: BadgeVariant; label: string }> = {
  employee: { variant: "neu", label: "Employee" },
  employer: { variant: "ok", label: "Employer" },
  subadmin: { variant: "info", label: "Subadmin" },
  superadmin: { variant: "brand", label: "Superadmin" },
};

export function RoleBadge({ role }: { role: string }) {
  const known = ROLE_BADGES[role.toLowerCase()];
  if (known) return <Badge variant={known.variant}>{known.label}</Badge>;
  const label = role ? role.charAt(0).toUpperCase() + role.slice(1) : "Unknown";
  return <Badge variant="neu">{label}</Badge>;
}

export default RoleBadge;

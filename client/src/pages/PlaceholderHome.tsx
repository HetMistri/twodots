import RoleShell from "../layouts/RoleShell";
import { Card, EmptyState, Lockbox } from "../components/ui/feedback";
import { Button } from "../components/ui/controls";
import { useAuth, type Role } from "../auth";

const COPY: Record<string, { heading: string; text: string }> = {
  employee: {
    heading: "Your employee home",
    text: "Your account is active. Profile building, CV upload and preferences arrive in a later phase — you can finish them then.",
  },
  employer: {
    heading: "Your employer home",
    text: "Your account is active. Candidate discovery, cart and checkout arrive in a later phase.",
  },
  admin: {
    heading: "Admin home",
    text: "Your account is active. Administration tools arrive in a later phase.",
  },
};

export default function PlaceholderHome({ area }: { area: "employee" | "employer" | "admin" }) {
  const { user } = useAuth();
  const role: Role = area === "admin" ? ((user?.role ?? "superadmin") as Role) : (area as Role);
  const copy = COPY[area];
  return (
    <RoleShell area={role} title="Dashboard">
      <div className="pagehead">
        <div>
          <h2>{copy.heading}</h2>
          <p className="sub">{copy.text}</p>
        </div>
      </div>
      <div className="stack">
        <Card>
          <EmptyState icon="home" title="Nothing here yet">
            <p>This is a Phase 1 placeholder. No features are available in this section yet, and nothing has been invented to fill it.</p>
          </EmptyState>
        </Card>
        <Lockbox title="Protected profiles stay locked">
          <p className="small">Contact details and CVs are never shown here. Access is granted only after a verified purchase in a later phase.</p>
        </Lockbox>
        {user && <p className="small mut">Signed in as {user.full_name} ({user.email}).</p>}
        <div className="row">
          <Button variant="sec" href="/">Back to home</Button>
        </div>
      </div>
    </RoleShell>
  );
}

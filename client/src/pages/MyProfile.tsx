import RoleShell from "../layouts/RoleShell";
import SettingsPage from "../pages/SettingsPage";
import { useAuth } from "../auth";

export default function MyProfile() {
  const { user } = useAuth();
  const role = (user?.role ?? "employee") as "employee" | "employer" | "subadmin" | "superadmin";
  return (
    <RoleShell area={role} title="Settings">
      <SettingsPage />
    </RoleShell>
  );
}

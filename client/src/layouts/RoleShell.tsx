import { useState, type ReactNode } from "react";
import { useAuth, type Role } from "../auth";
import Icon, { type IconName } from "../components/ui/Icon";
import { Badge } from "../components/ui/feedback";
import { Link, usePath } from "../router";

const ROLE_LABEL: Record<Role, string> = {
  employee: "Employee", employer: "Employer", subadmin: "Subadmin", superadmin: "Superadmin",
};

function initials(name: string): string {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]?.toUpperCase()).join("") || "?";
}

type NavItem = {
  label: string;
  to?: string;
  icon?: IconName;
  badge?: string;
  match?: (path: string) => boolean;
  group?: boolean;
};

function badgeNode(badge: string | undefined): ReactNode {
  if (!badge) return null;
  if (/^\d+$/.test(badge)) return <span className="cnt">{badge}</span>;
  if (badge === "permitted") return <Badge variant="info">{badge}</Badge>;
  if (badge === "No access") return <Badge variant="err">{badge}</Badge>;
  return <span className="cnt">{badge}</span>;
}

function roleNavItems(role: Role, has: (code: string) => boolean): NavItem[] {
  const activeHome = (p: string) => p === "/app/admin" || p === "/app/employee" || p === "/app/employer";
  const activeUsers = (p: string) => p === "/app/admin/users" || p.startsWith("/app/admin/users/");
  const activeAudit = (p: string) => p === "/app/admin/audit-logs";

  switch (role) {
    case "employee":
      return [
        { label: "Dashboard", to: "/app/employee", icon: "home", match: activeHome },
        { label: "My profile", to: "/auth/me/profile", icon: "user" },
        { label: "Upload CV", to: "/app/employee/upload-cv", icon: "up" },
        { label: "Review & confirm", to: "/app/employee/review-confirm", icon: "spark", badge: "1" },
        { label: "CV versions", to: "/app/employee/cv-versions", icon: "file" },
        { label: "Preferences", group: true },
        { label: "Visibility & jobs", to: "/app/employee/visibility-preferences", icon: "eye" },
        { label: "Support", to: "/app/employee/support", icon: "life" },
      ];
    case "employer":
      return [
        { label: "Dashboard", to: "/app/employer", icon: "home", match: activeHome },
        { label: "Candidate search", to: "/app/employer/search", icon: "search" },
        { label: "Cart", to: "/app/employer/cart", icon: "cart", badge: "2" },
        { label: "Purchased profiles", to: "/app/employer/purchases", icon: "shield", badge: "14" },
        { label: "Orders & payments", to: "/app/employer/orders-payments", icon: "scroll" },
        { label: "Download history", to: "/app/employer/download-history", icon: "dl" },
        { label: "Workspace", group: true },
        { label: "Company profile", to: "/app/employer/company-profile", icon: "brief" },
        { label: "Support", to: "/app/employer/support", icon: "life" },
      ];
    case "subadmin":
      return [
        { label: "Dashboard", to: "/app/admin", icon: "home", match: activeHome },
        ...(has("view_users") ? [{ label: "Users", to: "/app/admin/users", icon: "users", badge: "permitted", match: activeUsers }] : []),
        ...(has("manage_categories") ? [{ label: "Categories & skills", to: "/app/admin/categories-skills", icon: "layers" as IconName }] : []),
        ...(has("manage_profile_prices") ? [{ label: "Profile prices", to: "/app/admin/profile-prices", icon: "tag" as IconName }] : []),
        { label: "Orders & payments", to: "/app/admin/orders-payments", icon: "scroll" },
        { label: "Support tickets", to: "/app/admin/support-tickets", icon: "life", badge: "4" },
        ...(has("view_audit_logs") ? [{ label: "Audit log", to: "/app/admin/audit-logs", icon: "shield", match: activeAudit }] : []),
        { label: "Restricted", group: true },
        { label: "Permission groups", to: "/app/admin/permission-groups", icon: "ban", badge: "No access" },
      ];
    case "superadmin":
      return [
        { label: "Platform dashboard", to: "/app/admin", icon: "home", match: activeHome },
        { label: "Users", to: "/app/admin/users", icon: "users", match: activeUsers },
        { label: "Subadmins & groups", to: "/app/admin/subadmins-groups", icon: "key" },
        { label: "Commerce", group: true },
        { label: "Categories & skills", to: "/app/admin/categories-skills", icon: "layers" },
        { label: "Profile prices", to: "/app/admin/profile-prices", icon: "tag" },
        { label: "Orders & payments", to: "/app/admin/orders-payments", icon: "scroll" },
        { label: "Purchases & downloads", to: "/app/admin/purchases-downloads", icon: "shield" },
        { label: "Operations", group: true },
        { label: "Tickets & refunds", to: "/app/admin/tickets-refunds", icon: "life", badge: "6" },
        { label: "Audit log", to: "/app/admin/audit-logs", icon: "chart", match: activeAudit },
        { label: "Platform settings", to: "/app/admin/platform-settings", icon: "set" },
      ];
  }
}

export default function RoleShell({ area, title, children, footbar }: {
  area: Role; title: string; children: ReactNode; footbar?: ReactNode;
}) {
  const { user, permissions, logout, authError, refresh } = useAuth();
  const [open, setOpen] = useState(false);
  const path = usePath();
  const role = user?.role ?? area;
  const has = (code: string) => permissions.includes(code) || role === "superadmin";
  const items = roleNavItems(role, has);
  const isSettings = path === "/auth/me/profile";

  return (
    <div className="shell">
      <a href="#main-content" className="sr">Skip to content</a>
      {open && <div className="scrim" onClick={() => setOpen(false)} aria-hidden="true" />}
      <aside className={`side${open ? " open" : ""}`} aria-label={`${ROLE_LABEL[role]} navigation`}>
        <div className="brand">
          <span className="logo-mark" aria-hidden="true">2·</span>
          <div><b>Twodots</b><small>{ROLE_LABEL[role]} workspace</small></div>
        </div>
        {items.map((item) => {
          if (item.group) return <div key={item.label} className="grp">{item.label}</div>;
          const active = item.match ? item.match(path) : (item.to ? path === item.to : false);
          return (
            <Link key={item.to ?? item.label} to={item.to!} className="snav" aria-current={active ? "page" : undefined} onClick={() => setOpen(false)}>
              <Icon name={item.icon ?? "home"} /> {item.label}
              {badgeNode(item.badge)}
            </Link>
          );
        })}
        <div className="foot">
          <span className="rolechip"><Icon name="user" size="sm" /> {ROLE_LABEL[role]}</span>
          {role !== "superadmin" && (
            <Link to="/auth/me/profile" className="snav" aria-current={isSettings ? "page" : undefined} onClick={() => setOpen(false)}>
              <Icon name="set" /> Settings
            </Link>
          )}
          <button type="button" className="snav" onClick={async () => { await logout(); setOpen(false); }}>
            <Icon name="out" /> Log out
          </button>
        </div>
      </aside>
      <div className="main">
        <div className="top">
          <button type="button" className="iconbtn mobnav" aria-label={open ? "Close menu" : "Open menu"} aria-expanded={open} onClick={() => setOpen((v) => !v)}>
            <Icon name={open ? "x" : "menu"} />
          </button>
          <span className="ttl">{title}</span>
          {role === "employee" && (
            <button type="button" className="iconbtn" aria-label="Notifications, 2 unread">
              <Icon name="bell" /><span className="dot" />
            </button>
          )}
          {role === "employer" && (
            <Link to="/app/employer/cart" className="iconbtn" aria-label="Cart, 2 items">
              <Icon name="cart" /><span className="cnt">2</span>
            </Link>
          )}
          {role === "subadmin" && (
            <span className="badge b-brand"><Icon name="key" size="sm" /> Group: Ops — Categories & Tickets</span>
          )}
          {authError && (
            <span style={{ marginLeft: "auto" }}>
              <button type="button" className="btn sec sm" onClick={() => void refresh()}>Retry connection</button>
            </span>
          )}
          <span className="avatar" style={{ marginLeft: authError ? undefined : "auto" }} title={user?.full_name ?? ""} aria-label={user?.full_name ?? ""}>
            {user ? initials(user.full_name) : "?"}
          </span>
        </div>
        <div className="page" id="main-content">{children}</div>
        {footbar && <div className="footbar">{footbar}</div>}
      </div>
    </div>
  );
}

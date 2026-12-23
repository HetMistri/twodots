import { useState, type ReactNode } from "react";
import { useAuth, roleHome, type Role } from "../auth";
import Icon from "../components/ui/Icon";
import { Link } from "../router";

const ROLE_LABEL: Record<Role, string> = {
  employee: "Employee", employer: "Employer", subadmin: "Subadmin", superadmin: "Superadmin",
};

function initials(name: string): string {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]?.toUpperCase()).join("") || "?";
}

export default function RoleShell({ area, title, children }: {
  area: Role; title: string; children: ReactNode;
}) {
  const { user, logout, authError, refresh } = useAuth();
  const [open, setOpen] = useState(false);
  const home = user ? roleHome(user.role) : "/";
  return (
    <div className="shell">
      {open && <div className="scrim" onClick={() => setOpen(false)} aria-hidden="true" />}
      <aside className={`side${open ? " open" : ""}`}>
        <div className="brand">
          <span className="logo-mark" aria-hidden="true">2·</span>
          <div><b>Twodots</b><small>{ROLE_LABEL[user?.role ?? area]}</small></div>
        </div>
        <Link to={home} className="snav" aria-current={title === "Dashboard" ? "page" : undefined} onClick={() => setOpen(false)}>
          <Icon name="home" /> Dashboard
        </Link>
        <div className="foot">
          <span className="rolechip"><Icon name="user" size="sm" /> {ROLE_LABEL[user?.role ?? area]}</span>
          <button type="button" className="snav" style={{ marginTop: 8 }} onClick={async () => { await logout(); }}>
            <Icon name="out" /> Sign out
          </button>
        </div>
      </aside>
      <div className="main">
        <div className="top">
          <button type="button" className="iconbtn mobnav" aria-label={open ? "Close menu" : "Open menu"} aria-expanded={open} onClick={() => setOpen((v) => !v)}>
            <Icon name={open ? "x" : "menu"} />
          </button>
          <span className="ttl">{title}</span>
          {authError && (
            <span style={{ marginLeft: "auto" }}>
              <button type="button" className="btn sec sm" onClick={() => void refresh()}>Retry connection</button>
            </span>
          )}
          <span className="avatar" style={{ marginLeft: authError ? undefined : "auto" }} title={user?.full_name ?? ""} aria-label={user?.full_name ?? ""}>
            {user ? initials(user.full_name) : "?"}
          </span>
        </div>
        <div className="page">{children}</div>
      </div>
    </div>
  );
}

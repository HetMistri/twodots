import { useAuth, roleHome } from "../auth";
import Logo from "../components/ui/Logo";
import { Button } from "../components/ui/controls";
import { Link } from "../router";

export default function PublicNav() {
  const { user, logout } = useAuth();
  return (
    <div className="pubnav">
      <div className="pubnav-in">
        <Logo to="/" style={{ color: "var(--ink-900)" }} />
        <nav aria-label="Public">
          <Link to="/">Find candidates</Link>
          <Link to="/#how-it-works">How it works</Link>
          <Link to="/#find-candidates">Categories</Link>
        </nav>
        <span className="pubnav-acts">
          {user ? (
            <>
              <span className="small mut trunc" title={user.email}>{user.full_name}</span>
              <Button variant="ghost" sm href={roleHome(user.role)}>Dashboard</Button>
              <Button variant="sec" sm onClick={async () => { await logout(); }}>Sign out</Button>
            </>
          ) : (
            <>
              <Button variant="sec" sm href="/login" style={{ marginLeft: 8 } as React.CSSProperties}>Log in</Button>
              <Button variant="pri" sm href="/register">Create account</Button>
            </>
          )}
        </span>
      </div>
    </div>
  );
}

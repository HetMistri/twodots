import { useEffect, useState } from "react";
import { useAuth, roleHome } from "../auth";
import Logo from "../components/ui/Logo";
import { Button } from "../components/ui/controls";
import { Link, usePath } from "../router";

export default function PublicNav() {
  const { user, logout } = useAuth();
  const path = usePath();
  const [hash, setHash] = useState(window.location.hash);
  useEffect(() => {
    const onHash = () => setHash(window.location.hash);
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
  const onHome = path === "/";
  return (
    <div className="pubnav">
      <a href="#main-content" className="sr">Skip to content</a>
      <div className="pubnav-in">
        <Logo to="/" style={{ color: "var(--ink-900)" }} />
        <nav aria-label="Public">
          <Link to="/" aria-current={onHome && (!hash || hash === "#") ? "page" : undefined}>Find candidates</Link>
          <Link to="/#how-it-works" aria-current={onHome && hash === "#how-it-works" ? "page" : undefined}>How it works</Link>
          <Link to="/#find-candidates" aria-current={onHome && hash === "#find-candidates" ? "page" : undefined}>Categories</Link>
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

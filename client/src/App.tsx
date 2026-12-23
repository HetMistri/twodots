import { useEffect } from "react";
import { usePath, navigate } from "./router";
import { useAuth, roleHome, isAdminRole, type Role } from "./auth";
import PublicNav from "./layouts/PublicNav";
import RoleShell from "./layouts/RoleShell";
import AuthSplit from "./layouts/AuthSplit";
import { Alert, Card, EmptyState, Skeleton } from "./components/ui/feedback";
import { Button } from "./components/ui/controls";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Register from "./pages/Register";
import EmployeeRegister from "./pages/EmployeeRegister";
import EmployerRegister from "./pages/EmployerRegister";
import ForgotPassword from "./pages/ForgotPassword";
import ResetPassword from "./pages/ResetPassword";
import VerifyEmail from "./pages/VerifyEmail";
import Terms from "./pages/Terms";
import Privacy from "./pages/Privacy";
import NotFound from "./pages/NotFound";
import PlaceholderHome from "./pages/PlaceholderHome";

const TITLES: [string, string][] = [
  ["/login", "Log in · Twodots"],
  ["/register/employee", "Employee registration · Twodots"],
  ["/register/employer", "Employer registration · Twodots"],
  ["/register", "Create your account · Twodots"],
  ["/forgot-password", "Forgot password · Twodots"],
  ["/reset-password", "Reset password · Twodots"],
  ["/verify-email", "Verify email · Twodots"],
  ["/terms", "Terms of Service · Twodots"],
  ["/privacy", "Privacy Policy · Twodots"],
  ["/app/employee", "Employee · Twodots"],
  ["/app/employer", "Employer · Twodots"],
  ["/app/admin", "Admin · Twodots"],
  ["/", "Twodots — Hire proven talent"],
];

const AUTH_ROUTES = ["/login", "/register", "/register/employee", "/register/employer", "/forgot-password", "/reset-password", "/verify-email"];
const PUBLIC_ROUTES = ["/", "/terms", "/privacy"];

function LoadingSkeleton({ inApp }: { inApp: boolean }) {
  if (inApp) {
    return (
      <RoleShell area="employee" title="Dashboard">
        <Card><Skeleton lines={4} blockHeight={120} /></Card>
      </RoleShell>
    );
  }
  return (
    <AuthSplit sideTitle="Twodots" sideIntro="Loading…">
      <Card><Skeleton lines={4} blockHeight={80} /></Card>
    </AuthSplit>
  );
}

export default function App() {
  const path = usePath();
  const { user, status, refresh, signedOut } = useAuth();
  const inApp = path === "/app/employee" || path === "/app/employer" || path === "/app/admin";
  const isAuthRoute = AUTH_ROUTES.some((r) => path === r || path.startsWith(r + "?"));
  const isPublic = PUBLIC_ROUTES.includes(path);
  // Survives a reload of the signed-out URL so the notice is not misread as expiry.
  const loggedOutParam = new URLSearchParams(window.location.search).get("logged_out") === "1";

  useEffect(() => {
    const found = TITLES.find(([p]) => path === p || (p !== "/" && path.startsWith(p)));
    document.title = path.startsWith("/app") ? (found?.[1] ?? "Twodots") : (found?.[1] ?? "Page not found · Twodots");
  }, [path]);

  // Authenticated users never see auth pages; anon/expired never see app pages.
  useEffect(() => {
    if (status === "authed" && user && isAuthRoute) {
      navigate(roleHome(user.role), true);
    } else if ((status === "anon" || status === "expired") && inApp) {
      // Explicit logout must not be reported as an expiry.
      const target = signedOut || loggedOutParam ? "/login?logged_out=1" : `/login?expired=1&next=${encodeURIComponent(path)}`;
      navigate(target, true);
    }
  }, [status, user, path, isAuthRoute, inApp, signedOut, loggedOutParam]);

  // Auth-error (network) with nothing to show: retry screen in the target layout.
  if (status === "error") {
    return (
      <>
        <PublicNav />
        <div className="authwrap" style={{ paddingTop: 40 }}>
          <Card>
            <Alert variant="err" icon="alert" title="We couldn't check your session.">
              Check your connection and try again.
            </Alert>
            <div className="row" style={{ marginTop: 16 }}>
              <Button variant="pri" onClick={() => void refresh()}>Retry</Button>
              <Button variant="sec" href="/">Go to home</Button>
            </div>
          </Card>
        </div>
      </>
    );
  }

  if (status === "loading") return <LoadingSkeleton inApp={inApp} />;

  if (status === "authed" && user && isAuthRoute) return <LoadingSkeleton inApp={false} />;
  if ((status === "anon" || status === "expired") && inApp) return <LoadingSkeleton inApp />;

  // Protected role areas.
  if (inApp && user) {
    const area: "employee" | "employer" | "admin" = path === "/app/employee" ? "employee" : path === "/app/employer" ? "employer" : "admin";
    const allowed =
      area === "employee" ? user.role === "employee" :
      area === "employer" ? user.role === "employer" :
      isAdminRole(user.role);
    if (!allowed) {
      const ownArea: Role = user.role === "employee" ? "employee" : user.role === "employer" ? "employer" : "superadmin";
      const ownHome = roleHome(user.role);
      return (
        <RoleShell area={ownArea} title="Dashboard">
          <Card>
            <EmptyState
              icon="ban"
              danger
              title="You don't have access"
              action={<Button variant="pri" href={ownHome}>Go to your dashboard</Button>}
            >
              <p className="small mut">This section requires a permission you don't hold. You are signed in as {user.full_name}.</p>
            </EmptyState>
          </Card>
        </RoleShell>
      );
    }
    return <PlaceholderHome area={area} />;
  }

  let page: React.ReactNode;
  let shell: "public" | "bare" = "public";
  if (path === "/") page = <Home />;
  else if (path === "/login") { page = <Login />; shell = "bare"; }
  else if (path === "/register") { page = <Register />; shell = "bare"; }
  else if (path === "/register/employee") { page = <EmployeeRegister />; shell = "bare"; }
  else if (path === "/register/employer") { page = <EmployerRegister />; shell = "bare"; }
  else if (path === "/forgot-password") { page = <ForgotPassword />; shell = "bare"; }
  else if (path === "/reset-password") { page = <ResetPassword />; shell = "bare"; }
  else if (path === "/verify-email") { page = <VerifyEmail />; shell = "bare"; }
  else if (path === "/terms") page = <Terms />;
  else if (path === "/privacy") page = <Privacy />;
  else page = <NotFound />;

  if (shell === "bare") return <>{page}</>;
  void isPublic;
  return (
    <>
      <PublicNav />
      {page}
    </>
  );
}

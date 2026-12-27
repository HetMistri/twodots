import { useEffect, useRef, useState } from "react";
import { usePath, navigate } from "./router";
import { useAuth, roleHome, isAdminRole, type Role } from "./auth";
import PublicNav from "./layouts/PublicNav";
import RoleShell from "./layouts/RoleShell";
import AuthSplit from "./layouts/AuthSplit";
import { Card, EmptyState, Skeleton } from "./components/ui/feedback";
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
import AdminUsers from "./pages/AdminUsers";
import AdminUserDetail from "./pages/AdminUserDetail";
import AdminActivityLogs from "./pages/AdminActivityLogs";
import AdminCategoriesSkills from "./pages/AdminCategoriesSkills";
import AdminProfilePrices from "./pages/AdminProfilePrices";
import AdminPlatformSettings from "./pages/AdminPlatformSettings";
import MyProfile from "./pages/MyProfile";
import EmployeeDashboard from "./pages/employee/EmployeeDashboard";
import CVUpload from "./pages/employee/CVUpload";
import ExtractionReview from "./pages/employee/ExtractionReview";
import ProfileConfirm from "./pages/employee/ProfileConfirm";
import Preferences from "./pages/employee/Preferences";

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
  ["/app/employee/cv-upload", "CV upload · Twodots"],
  ["/app/employee/extraction-review", "Extraction review · Twodots"],
  ["/app/employee/profile-confirm", "Profile confirm · Twodots"],
  ["/app/employee/preferences", "Preferences · Twodots"],
  ["/app/employer", "Employer · Twodots"],
  ["/app/admin", "Admin · Twodots"],
  ["/app/admin/users", "Users · Twodots"],
  ["/app/admin/audit-logs", "Audit log · Twodots"],
  ["/app/admin/categories-skills", "Categories & skills · Twodots"],
  ["/app/admin/profile-prices", "Profile prices · Twodots"],
  ["/app/admin/platform-settings", "Platform settings · Twodots"],
  ["/auth/me/profile", "Settings · Twodots"],
  ["/", "Twodots — Hire proven talent"],
];

const AUTH_ROUTES = ["/login", "/register", "/register/employee", "/register/employer", "/forgot-password", "/reset-password", "/verify-email"];
const PUBLIC_ROUTES = ["/", "/terms", "/privacy"];

function sessionUnavailableCopy(status: number | null): { heading: string; body: string } {
  if (status === 0) return { heading: "We couldn't check your session.", body: "Check your connection and try again." };
  if (status !== null && status >= 500) return { heading: "Server unavailable — we couldn't check your session.", body: "Our service is temporarily unavailable. Please try again in a moment. Your session has not expired." };
  return { heading: "We couldn't check your session.", body: "Please try again." };
}

function SessionRetryButton() {
  const { refresh, retrying } = useAuth();
  const [busy, setBusy] = useState(false);
  const pending = busy || retrying;
  return (
    <Button
      variant="pri"
      disabled={pending}
      aria-disabled={pending || undefined}
      onClick={async () => {
        setBusy(true);
        try { await refresh(); } finally { setBusy(false); }
      }}
    >
      {pending ? "Retrying…" : "Retry"}
    </Button>
  );
}

function SessionErrorBanner() {
  const { authErrorStatus } = useAuth();
  const copy = sessionUnavailableCopy(authErrorStatus);
  return (
    <div style={{ maxWidth: 1180, margin: "16px auto 0", padding: "0 24px" }}>
      <div className="alert a-warn" role="status">
        <div style={{ flex: 1 }}>
          <p className="small"><b>{copy.heading}</b> {copy.body}</p>
        </div>
        <SessionRetryButton />
      </div>
    </div>
  );
}

function SessionErrorScreen() {
  const { authErrorStatus } = useAuth();
  const copy = sessionUnavailableCopy(authErrorStatus);
  const headingRef = useRef<HTMLHeadingElement>(null);
  useEffect(() => { headingRef.current?.focus(); }, []);
  return (
    <main className="authwrap" style={{ paddingTop: 56 }}>
      <Card className="empty">
        <h1 ref={headingRef} tabIndex={-1} style={{ fontSize: 24, outline: "none" }}>{copy.heading}</h1>
        <p className="small mut" style={{ margin: "10px auto 20px", maxWidth: "44ch" }}>{copy.body}</p>
        <div className="row" style={{ justifyContent: "center" }}>
          <SessionRetryButton />
          <Button variant="sec" href="/">Go home</Button>
        </div>
      </Card>
    </main>
  );
}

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
  const { user, status, signedOut } = useAuth();
  const inApp = path.startsWith("/app/");
  const isAuthRoute = AUTH_ROUTES.some((r) => path === r || path.startsWith(r + "?"));
  const isProfileRoute = path === "/auth/me/profile";
  const isPublic = PUBLIC_ROUTES.includes(path);
  // Survives a reload of the signed-out URL so the notice is not misread as expiry.
  const loggedOutParam = new URLSearchParams(window.location.search).get("logged_out") === "1";

  useEffect(() => {
    if (status === "error" && (isAuthRoute || inApp || isProfileRoute)) {
      document.title = "We couldn't check your session · Twodots";
      return;
    }
    let title: string | undefined;
    if (/^\/app\/admin\/users\/\d+\/activity$/.test(path)) {
      title = "User activity · Twodots";
    } else if (/^\/app\/admin\/users\/\d+$/.test(path)) {
      title = "User profile · Twodots";
    } else {
      const found = TITLES.find(([p]) => path === p || (p !== "/" && path.startsWith(p)));
      title = found?.[1];
    }
    document.title = path.startsWith("/app") ? (title ?? "Twodots") : (title ?? "Page not found · Twodots");
  }, [path, status, isAuthRoute, inApp, isProfileRoute]);

  // Authenticated users never see auth pages; anon/expired never see app pages.
  useEffect(() => {
    if (status === "authed" && user && isAuthRoute) {
      navigate(roleHome(user.role), true);
    } else if ((status === "anon" || status === "expired") && inApp) {
      // Explicit logout must not be reported as an expiry.
      const target = signedOut || loggedOutParam ? "/login?logged_out=1" : `/login?expired=1&next=${encodeURIComponent(path)}`;
      navigate(target, true);
    } else if ((status === "anon" || status === "expired") && isProfileRoute) {
      navigate(`/login?expired=1&next=${encodeURIComponent(path)}`, true);
    }
  }, [status, user, path, isAuthRoute, inApp, isProfileRoute, signedOut, loggedOutParam]);

  if (status === "loading") return <LoadingSkeleton inApp={inApp} />;

  // Session check failed (network/5xx — never anon/expired): gate auth and
  // protected routes in place (URL unchanged, no form, no redirect);
  // public routes and NotFound render normally under a persistent banner.
  if (status === "error" && (isAuthRoute || inApp || isProfileRoute)) {
    return <SessionErrorScreen />;
  }
  const sessionBanner = status === "error" ? <SessionErrorBanner /> : null;

  if (status === "authed" && user && isAuthRoute) return <LoadingSkeleton inApp={false} />;
  if ((status === "anon" || status === "expired") && inApp) return <LoadingSkeleton inApp />;
  if ((status === "anon" || status === "expired") && isProfileRoute) return <LoadingSkeleton inApp={false} />;

  // Protected role areas.
  if (inApp && user) {
    const area: "employee" | "employer" | "admin" = path.startsWith("/app/employee") ? "employee" : path.startsWith("/app/employer") ? "employer" : "admin";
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
    // Admin sub-routes: render the dedicated admin pages instead of the placeholder.
    if (area === "admin") {
      if (path === "/app/admin/users") return <AdminUsers />;
      if (/^\/app\/admin\/users\/\d+$/.test(path) || /^\/app\/admin\/users\/\d+\/activity$/.test(path)) {
        return <AdminUserDetail />;
      }
      if (path === "/app/admin/audit-logs") return <AdminActivityLogs />;
      if (path === "/app/admin/categories-skills") return <AdminCategoriesSkills />;
      if (path === "/app/admin/profile-prices") return <AdminProfilePrices />;
      if (path === "/app/admin/platform-settings") return <AdminPlatformSettings />;
    }
    // Employee sub-routes: render the dedicated employee pages instead of the placeholder.
    if (area === "employee") {
      if (path === "/app/employee") return <EmployeeDashboard />;
      if (path === "/app/employee/cv-upload") return <CVUpload />;
      if (path === "/app/employee/extraction-review") return <ExtractionReview />;
      if (path === "/app/employee/profile-confirm") return <ProfileConfirm />;
      if (path === "/app/employee/preferences") return <Preferences />;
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
  else if (path === "/auth/me/profile") {
    if (!user) return <LoadingSkeleton inApp={false} />;
    page = <MyProfile />;
    shell = "bare";
  }
  else page = <NotFound />;

  if (shell === "bare") return <>{sessionBanner}{page}</>;
  void isPublic;
  return (
    <>
      <PublicNav />
      {sessionBanner}
      {page}
    </>
  );
}

import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { ApiError, api, ensureCsrf } from "./api";
import { navigate, safeNext } from "./router";

export type Role = "employee" | "employer" | "subadmin" | "superadmin";
export type User = { id: number; email: string; full_name: string; role: Role; permissions: string[] } | null;
export type AuthStatus = "loading" | "anon" | "authed" | "expired" | "error";

export function roleHome(role: Role | string): string {
  if (role === "employee") return "/app/employee";
  if (role === "employer") return "/app/employer";
  return "/app/admin";
}

export function isAdminRole(role: Role | string): boolean {
  return role === "subadmin" || role === "superadmin";
}

type AuthCtx = {
  user: User;
  permissions: string[];
  status: AuthStatus;
  authError: boolean;
  signedOut: boolean;
  refresh: () => Promise<void>;
  login: (email: string, password: string) => Promise<NonNullable<User>>;
  logout: () => Promise<void>;
};

const AuthContext = createContext<AuthCtx>({
  user: null, permissions: [], status: "loading", authError: false, signedOut: false,
  refresh: async () => {}, login: async () => { throw new Error('unavailable'); }, logout: async () => {},
});

type MeResponse = { user: NonNullable<User>; permissions?: string[] };

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User>(null);
  const [permissions, setPermissions] = useState<string[]>([]);
  const [status, setStatus] = useState<AuthStatus>("loading");
  const [authError, setAuthError] = useState(false);
  // True only when the session ended because the user explicitly signed out.
  // Drives the /login?logged_out=1 notice; genuine expiry uses expired=1.
  const [signedOut, setSignedOut] = useState(false);
  const userRef = useRef<User>(null);
  userRef.current = user;

  const refresh = useCallback(async () => {
    try {
      await ensureCsrf();
      const data = await api<MeResponse>("/auth/me");
      setUser(data.user);
      setPermissions(data.permissions || data.user.permissions || []);
      setStatus("authed");
      setAuthError(false);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        const hadUser = !!userRef.current;
        setUser(null);
        setPermissions([]);
        setAuthError(false);
        if (hadUser) setSignedOut(false);
        setStatus(hadUser ? "expired" : "anon");
      } else {
        // Network/unexpected error: preserve any stale identity, flag retry.
        setAuthError(true);
        setStatus(userRef.current ? "authed" : "error");
      }
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const login = useCallback(async (email: string, password: string): Promise<NonNullable<User>> => {
    await ensureCsrf();
    const data = await api<MeResponse>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
    setUser(data.user);
    setPermissions(data.permissions || data.user.permissions || []);
    setStatus("authed");
    setSignedOut(false);
    setAuthError(false);
    return data.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      await ensureCsrf();
      await api("/auth/logout", { method: "POST" });
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        // Session already gone server-side — safe to clear local state.
        setUser(null);
        setPermissions([]);
        setStatus("anon");
        setSignedOut(true);
        setAuthError(false);
        return;
      }
      // Any other failure (403/network/5xx): server session may
      // still be valid, so stay signed in and surface the error. Do not throw:
      // callers (RoleShell/PublicNav) do not catch.
      setAuthError(true);
      return;
    }
    setUser(null);
    setPermissions([]);
    setStatus("anon");
    setSignedOut(true);
    setAuthError(false);
  }, []);

  return (
    <AuthContext.Provider value={{ user, permissions, status, authError, signedOut, refresh, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() { return useContext(AuthContext); }

/** Navigate after login to a validated `next` or the role home. */
export function postLoginNavigate(user: NonNullable<User>) {
  const params = new URLSearchParams(window.location.search);
  const next = safeNext(params.get("next"));
  navigate(next || roleHome(user.role), true);
}

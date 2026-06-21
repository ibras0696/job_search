import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { authApi, mapUser } from '@/lib/api/auth';

export type UserRole = 'seeker' | 'superadmin';
export type UserStatus = 'pending' | 'active' | 'blocked';

export interface AuthUser {
  id: string;
  email: string;
  displayName: string | null;
  role: UserRole;
  status: UserStatus;
}

interface AuthContextValue {
  user: AuthUser | null;
  isAuthenticated: boolean;
  // True until the initial GET /auth/me bootstrap resolves; guards must wait on it.
  isBootstrapping: boolean;
  setUser: (u: AuthUser | null) => void;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isBootstrapping, setIsBootstrapping] = useState(true);

  // Restore the session from the HttpOnly cookie on first load (page refresh,
  // deep link). The response interceptor silently refreshes an expired access
  // cookie, so a still-valid refresh cookie keeps the user signed in.
  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const res = await authApi.me();
        if (!cancelled && res.data.ok && res.data.data) {
          setUser(mapUser(res.data.data));
        }
      } catch {
        // No valid session - stay logged out.
      } finally {
        if (!cancelled) setIsBootstrapping(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // Best-effort; clear local state regardless.
    } finally {
      setUser(null);
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, isAuthenticated: user !== null, isBootstrapping, setUser, logout }),
    [user, isBootstrapping, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}

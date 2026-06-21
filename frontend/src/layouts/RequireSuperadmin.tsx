import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';

// Client-side gate for /admin/* routes. The real enforcement is server-side
// (every /superadmin/* handler requires the superadmin role and 403s otherwise);
// this just keeps a non-admin from landing on an empty admin page by URL.
export function RequireSuperadmin() {
  const { user } = useAuth();
  if (user?.role !== 'superadmin') return <Navigate to="/dashboard" replace />;
  return <Outlet />;
}

import { Navigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { useDevice } from '@/contexts/DeviceContext';
import { DesktopLayout } from './DesktopLayout';
import { MobileLayout } from './MobileLayout';

// One codebase, two UI layers — `useDevice()` picks the shell (CONVENTIONS §6).
// Gated on a live session: unauthenticated visitors are sent to /auth.

export function AppLayout() {
  const { isMobile } = useDevice();
  const { isAuthenticated, isBootstrapping } = useAuth();

  // Wait for the GET /auth/me bootstrap so a refresh on a deep link does not
  // flash the login screen for an already-signed-in user.
  if (isBootstrapping) return null;
  if (!isAuthenticated) return <Navigate to="/auth" replace />;

  return isMobile ? <MobileLayout /> : <DesktopLayout />;
}

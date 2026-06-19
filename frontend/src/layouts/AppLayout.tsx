import { useDevice } from '@/contexts/DeviceContext';
import { DesktopLayout } from './DesktopLayout';
import { MobileLayout } from './MobileLayout';

// One codebase, two UI layers — `useDevice()` picks the shell (CONVENTIONS §6).

export function AppLayout() {
  const { isMobile } = useDevice();
  return isMobile ? <MobileLayout /> : <DesktopLayout />;
}

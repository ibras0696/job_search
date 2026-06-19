import { createContext, useContext, useEffect, useState } from 'react';
import type { ReactNode } from 'react';

type Device = 'desktop' | 'mobile';

interface DeviceContextValue {
  device: Device;
  isMobile: boolean;
}

// Matches the design breakpoint where the sidebar collapses (base.css 860px).
const MOBILE_BREAKPOINT = 860;

const DeviceContext = createContext<DeviceContextValue | null>(null);

function currentDevice(): Device {
  return window.innerWidth <= MOBILE_BREAKPOINT ? 'mobile' : 'desktop';
}

export function DeviceProvider({ children }: { children: ReactNode }) {
  const [device, setDevice] = useState<Device>(currentDevice);

  useEffect(() => {
    const onResize = () => setDevice(currentDevice());
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  return (
    <DeviceContext.Provider value={{ device, isMobile: device === 'mobile' }}>
      {children}
    </DeviceContext.Provider>
  );
}

export function useDevice(): DeviceContextValue {
  const ctx = useContext(DeviceContext);
  if (!ctx) throw new Error('useDevice must be used within DeviceProvider');
  return ctx;
}

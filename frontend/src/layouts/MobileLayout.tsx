import { Lightning } from '@phosphor-icons/react';
import { NavLink, Outlet } from 'react-router-dom';
import { ThemeSegmented } from '@/components/ThemeSegmented';
import { cn } from '@/components/ui/cn';
import { useAuth } from '@/contexts/AuthContext';
import { MOBILE_NAV, MOBILE_NAV_ADMIN } from './nav';
import '@/styles/mobile.css';

// Native mobile shell: top brand bar + bottom tab nav (TZ §13.2).

export function MobileLayout() {
  const { user } = useAuth();
  const nav = user?.role === 'superadmin' ? MOBILE_NAV_ADMIN : MOBILE_NAV;
  return (
    <div className="mobile-shell">
      <main className="mobile-main">
        <div className="mobile-topbar">
          <a className="brand" href="/">
            <span className="mk">
              <Lightning weight="fill" />
            </span>
            JobPilot
          </a>
          <ThemeSegmented />
        </div>
        <Outlet />
      </main>
      <nav className="bottom-nav">
        {nav.map((item) => (
          <NavLink key={item.to} to={item.to} className={({ isActive }) => cn('bn-item', isActive && 'on')}>
            {item.icon}
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}

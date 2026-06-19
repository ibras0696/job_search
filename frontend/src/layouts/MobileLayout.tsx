import { Lightning } from '@phosphor-icons/react';
import { NavLink, Outlet } from 'react-router-dom';
import { ThemeSegmented } from '@/components/ThemeSegmented';
import { cn } from '@/components/ui/cn';
import { MOBILE_NAV } from './nav';
import '@/styles/mobile.css';

// Native mobile shell: top brand bar + bottom tab nav (TZ §13.2).

export function MobileLayout() {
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
        {MOBILE_NAV.map((item) => (
          <NavLink key={item.to} to={item.to} className={({ isActive }) => cn('bn-item', isActive && 'on')}>
            {item.icon}
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}

import { Lightning } from '@phosphor-icons/react';
import { NavLink, Outlet } from 'react-router-dom';
import { ThemeSegmented } from '@/components/ThemeSegmented';
import { Avatar } from '@/components/ui';
import { cn } from '@/components/ui/cn';
import { NAV_GROUPS } from './nav';

// Sidebar shell from base.css (.side / .snav / .ni / .sfoot). Page content
// renders into <main class="main"> via <Outlet>.

export function DesktopLayout() {
  return (
    <>
      <aside className="side">
        <a className="brand" href="/">
          <span className="mk">
            <Lightning weight="fill" />
          </span>
          JobPilot
        </a>
        <nav className="snav">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <div className="sg">{group.label}</div>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) => cn('ni', isActive && 'on')}
                >
                  {item.icon}
                  {item.label}
                  {item.badge ? <span className="nbadge">{item.badge}</span> : null}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <ThemeSegmented />
        <div className="sfoot">
          {/* MOCK-MOCK: replace with the authenticated user from GET /auth/me */}
          <Avatar initials="JP" />
          <div>
            <div className="nm">Гость MOCK</div>
            <div className="rl">seeker</div>
          </div>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </>
  );
}

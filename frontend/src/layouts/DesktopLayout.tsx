import { Lightning, SignOut } from '@phosphor-icons/react';
import { NavLink, Outlet } from 'react-router-dom';
import { ThemeSegmented } from '@/components/ThemeSegmented';
import { Avatar } from '@/components/ui';
import { cn } from '@/components/ui/cn';
import { useAuth } from '@/contexts/AuthContext';
import { NAV_ADMIN, NAV_GROUPS } from './nav';

// Initials from the display name (or email local-part) for the sidebar avatar.
function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return (parts[0]?.slice(0, 2) ?? '??').toUpperCase();
}

// Sidebar shell from base.css (.side / .snav / .ni / .sfoot). Page content
// renders into <main class="main"> via <Outlet>.

export function DesktopLayout() {
  const { user, logout } = useAuth();
  const name = user?.displayName ?? user?.email ?? 'Аккаунт';
  const groups = user?.role === 'superadmin' ? [...NAV_GROUPS, NAV_ADMIN] : NAV_GROUPS;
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
          {groups.map((group) => (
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
          <Avatar initials={initialsOf(name)} />
          <div style={{ minWidth: 0, flex: 1 }}>
            <div className="nm">{name}</div>
            <div className="rl">{user?.role ?? ''}</div>
          </div>
          <button className="ni" type="button" onClick={() => void logout()} aria-label="Выйти" style={{ padding: 6 }}>
            <SignOut />
          </button>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </>
  );
}

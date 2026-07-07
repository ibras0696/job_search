import { useState } from 'react';
import { CaretLeft, CaretRight, Lightning, SignOut } from '@phosphor-icons/react';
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
  const [collapsed, setCollapsed] = useState(false);
  const [hovered, setHovered] = useState(false);
  const [suppressHover, setSuppressHover] = useState(false);
  const name = user?.displayName ?? user?.email ?? 'Аккаунт';
  const groups = user?.role === 'superadmin' ? [...NAV_GROUPS, NAV_ADMIN] : NAV_GROUPS;
  const isCollapsed = collapsed && !hovered;
  return (
    <>
      <aside
        className={cn('side', isCollapsed && 'is-collapsed')}
        onMouseEnter={() => collapsed && !suppressHover && setHovered(true)}
        onMouseLeave={() => {
          setHovered(false);
          setSuppressHover(false);
        }}
      >
        <a className="brand" href="/">
          <span className="mk">
            <Lightning weight="fill" />
          </span>
          <span className="brand-name">JobPilot</span>
        </a>
        <button
          className="side-toggle"
          type="button"
          aria-label={collapsed ? 'Развернуть меню' : 'Свернуть меню'}
          onClick={() => {
            setHovered(false);
            setSuppressHover(!collapsed);
            setCollapsed((value) => !value);
          }}
        >
          {collapsed ? <CaretRight /> : <CaretLeft />}
        </button>
        <nav className="snav">
          {groups.map((group) => (
            <div key={group.label}>
              <div className="sg">{group.label}</div>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) => cn('ni', isActive && 'on')}
                  title={isCollapsed ? item.label : undefined}
                >
                  {item.icon}
                  <span className="nav-label">{item.label}</span>
                  {item.badge ? <span className="nbadge">{item.badge}</span> : null}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <ThemeSegmented />
        <div className="sfoot">
          <Avatar initials={initialsOf(name)} />
          <div className="sfoot-user" style={{ minWidth: 0, flex: 1 }}>
            <div className="nm">{name}</div>
            <div className="rl">{user?.role ?? ''}</div>
          </div>
          <button className="ni side-logout" type="button" onClick={() => void logout()} aria-label="Выйти" style={{ padding: 6 }}>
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

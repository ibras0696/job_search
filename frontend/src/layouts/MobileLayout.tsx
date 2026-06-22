import { CaretRight, DotsThreeOutline, Lightning, SignOut, X } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { ThemeSegmented } from '@/components/ThemeSegmented';
import { cn } from '@/components/ui/cn';
import { useAuth } from '@/contexts/AuthContext';
import { MOBILE_NAV, MOBILE_NAV_ADMIN, NAV_ADMIN, NAV_GROUPS } from './nav';
import '@/styles/mobile.css';

// Native mobile shell: top brand bar + bottom tab nav (4 tabs) + an "Ещё" button
// that opens a full module sheet so every module stays reachable (TZ §13.2).

function initials(name: string): string {
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return name.slice(0, 2).toUpperCase();
}

function MoreSheet({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { user, logout } = useAuth();
  const name = user?.displayName ?? user?.email ?? 'Аккаунт';
  const groups = user?.role === 'superadmin' ? [...NAV_GROUPS, NAV_ADMIN] : NAV_GROUPS;

  // Lock body scroll while the sheet is open.
  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => { document.body.style.overflow = prev; };
  }, [open]);

  return (
    <div className={cn('more-overlay', open && 'open')} onClick={onClose} aria-hidden={!open}>
      <div className="more-sheet" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Все разделы">
        <div className="more-grab" />
        <div className="more-head">
          <div className="more-user">
            <span className="more-av">{initials(name)}</span>
            <div>
              <div className="more-nm">{name}</div>
              <div className="more-rl">{user?.role === 'superadmin' ? 'Администратор' : 'Соискатель'}</div>
            </div>
          </div>
          <button className="more-close" onClick={onClose} aria-label="Закрыть"><X /></button>
        </div>

        <div className="more-scroll">
          {groups.map((group) => (
            <div className="more-sec" key={group.label}>
              <div className="more-sec-label">{group.label}</div>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={onClose}
                  className={({ isActive }) => cn('more-row', isActive && 'on')}
                >
                  <span className="more-ic">{item.icon}</span>
                  <span className="more-lb">{item.label}</span>
                  <CaretRight className="more-cr" />
                </NavLink>
              ))}
            </div>
          ))}

          <div className="more-sec">
            <div className="more-sec-label">Оформление</div>
            <div className="more-theme"><ThemeSegmented /></div>
          </div>

          <button className="more-logout" onClick={() => void logout()}>
            <SignOut /> Выйти из аккаунта
          </button>
        </div>
      </div>
    </div>
  );
}

export function MobileLayout() {
  const { user } = useAuth();
  const nav = user?.role === 'superadmin' ? MOBILE_NAV_ADMIN : MOBILE_NAV;
  const [moreOpen, setMoreOpen] = useState(false);
  const location = useLocation();

  // Close the sheet on navigation (covers back/forward too).
  useEffect(() => { setMoreOpen(false); }, [location.pathname]);

  return (
    <div className="mobile-shell">
      <main className="mobile-main">
        <div className="mobile-topbar">
          <a className="brand" href="/">
            <span className="mk"><Lightning weight="fill" /></span>
            JobPilot
          </a>
          <button className="topbar-more" onClick={() => setMoreOpen(true)} aria-label="Меню">
            <DotsThreeOutline weight="fill" />
          </button>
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
        <button
          className={cn('bn-item', moreOpen && 'on')}
          onClick={() => setMoreOpen(true)}
          aria-label="Ещё"
        >
          <DotsThreeOutline />
          <span>Ещё</span>
        </button>
      </nav>

      <MoreSheet open={moreOpen} onClose={() => setMoreOpen(false)} />
    </div>
  );
}

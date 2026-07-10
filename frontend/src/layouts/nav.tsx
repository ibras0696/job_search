import {
  Bell,
  Browsers,
  ChartBar,
  ChatCircleDots,
  Funnel,
  Gauge,
  Gear,
  GraduationCap,
  Lightning,
  LockKey,
  MagnifyingGlass,
  PlugsConnected,
  Pulse,
  ReadCvLogo,
  ShieldCheck,
  Table,
  Users,
} from '@phosphor-icons/react';
import type { ReactNode } from 'react';

// Sidebar nav model, grouped like dashboard.html (Работа / Профиль / Система).

export interface NavItem {
  to: string;
  label: string;
  icon: ReactNode;
  badge?: number;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    label: 'Работа',
    items: [
      { to: '/dashboard', label: 'Дешборд', icon: <Gauge /> },
      { to: '/search', label: 'Поиск вакансий', icon: <MagnifyingGlass /> },
      { to: '/autopilot', label: 'Авто-отклики', icon: <Lightning /> },
      { to: '/monitoring', label: 'Мониторинг', icon: <Pulse /> },
      { to: '/funnel', label: 'Воронка', icon: <Funnel /> },
      { to: '/chat', label: 'AI-ассистент', icon: <ChatCircleDots /> },
      { to: '/interview', label: 'Интервью', icon: <GraduationCap /> },
    ],
  },
  {
    label: 'Профиль',
    items: [
      { to: '/resumes', label: 'Резюме', icon: <ReadCvLogo /> },
      { to: '/sources', label: 'Источники', icon: <PlugsConnected /> },
      { to: '/hh-web', label: 'hh.ru (веб-сессия)', icon: <Browsers /> },
      { to: '/analytics', label: 'Аналитика', icon: <ChartBar /> },
    ],
  },
  {
    label: 'Система',
    items: [
      { to: '/notifications', label: 'Уведомления', icon: <Bell /> },
      { to: '/settings', label: 'Настройки', icon: <Gear /> },
    ],
  },
];

// Admin-only group: appended to the sidebar when the user is a superadmin.
export const NAV_ADMIN: NavGroup = {
  label: 'Администрирование',
  items: [
    { to: '/admin/moderation', label: 'Модерация', icon: <ShieldCheck /> },
    { to: '/admin/users', label: 'Пользователи', icon: <Users /> },
    { to: '/admin/analytics', label: 'Аналитика', icon: <ChartBar /> },
    { to: '/admin/security', label: 'Безопасность', icon: <LockKey /> },
    { to: '/admin/tables', label: 'Таблицы', icon: <Table /> },
  ],
};

// Primary destinations for the mobile bottom nav (4 tabs). The 5th slot is an
// "Ещё" button that opens the full module sheet, so every module stays reachable.
export const MOBILE_NAV: NavItem[] = [
  { to: '/dashboard', label: 'Дешборд', icon: <Gauge /> },
  { to: '/search', label: 'Поиск', icon: <MagnifyingGlass /> },
  { to: '/funnel', label: 'Воронка', icon: <Funnel /> },
  { to: '/resumes', label: 'Резюме', icon: <ReadCvLogo /> },
];

// Mobile bottom nav for superadmins: lead with the moderation queue.
export const MOBILE_NAV_ADMIN: NavItem[] = [
  { to: '/admin/moderation', label: 'Модерация', icon: <ShieldCheck /> },
  { to: '/admin/users', label: 'Юзеры', icon: <Users /> },
  { to: '/dashboard', label: 'Дешборд', icon: <Gauge /> },
  { to: '/funnel', label: 'Воронка', icon: <Funnel /> },
];

import {
  Bell,
  ChartBar,
  ChatCircleDots,
  Funnel,
  Gauge,
  Gear,
  GraduationCap,
  Lightning,
  MagnifyingGlass,
  PlugsConnected,
  ReadCvLogo,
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

// Primary destinations for the mobile bottom nav (TZ §13.2).
export const MOBILE_NAV: NavItem[] = [
  { to: '/dashboard', label: 'Дешборд', icon: <Gauge /> },
  { to: '/search', label: 'Поиск', icon: <MagnifyingGlass /> },
  { to: '/funnel', label: 'Воронка', icon: <Funnel /> },
  { to: '/chat', label: 'Чат', icon: <ChatCircleDots /> },
  { to: '/settings', label: 'Ещё', icon: <Gear /> },
];

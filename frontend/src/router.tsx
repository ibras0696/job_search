import { Navigate, createBrowserRouter } from 'react-router-dom';
import { AppLayout } from '@/layouts/AppLayout';
import { AdminAnalyticsPage } from '@/pages/AdminAnalyticsPage';
import { AdminModerationPage } from '@/pages/AdminModerationPage';
import { AdminSecurityPage } from '@/pages/AdminSecurityPage';
import { AdminTablesPage } from '@/pages/AdminTablesPage';
import { AdminUserPage } from '@/pages/AdminUserPage';
import { AnalyticsPage } from '@/pages/AnalyticsPage';
import { ApplicationPage } from '@/pages/ApplicationPage';
import { AuthPage } from '@/pages/AuthPage';
import { AutopilotPage } from '@/pages/AutopilotPage';
import { ChatPage } from '@/pages/ChatPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { FunnelPage } from '@/pages/FunnelPage';
import { HhWebPage } from '@/pages/HhWebPage';
import { WebSessionsPage } from '@/pages/WebSessionsPage';
import { InterviewPage } from '@/pages/InterviewPage';
import { LandingPage } from '@/pages/LandingPage';
import { MonitoringPage } from '@/pages/MonitoringPage';
import { RequireSuperadmin } from '@/layouts/RequireSuperadmin';
import { NotificationsPage } from '@/pages/NotificationsPage';
import { ResumesPage } from '@/pages/ResumesPage';
import { SearchPage } from '@/pages/SearchPage';
import { SettingsPage } from '@/pages/SettingsPage';
import { SourcesPage } from '@/pages/SourcesPage';
import { VacancyPage } from '@/pages/VacancyPage';

// Route tree mirroring the screens in design/app/ (TZ §22.1).
export const router = createBrowserRouter([
  { path: '/', element: <LandingPage /> },
  { path: '/auth', element: <AuthPage /> },
  {
    element: <AppLayout />,
    children: [
      { path: '/dashboard', element: <DashboardPage /> },
      { path: '/search', element: <SearchPage /> },
      { path: '/vacancy/:id?', element: <VacancyPage /> },
      { path: '/autopilot', element: <AutopilotPage /> },
      { path: '/funnel', element: <FunnelPage /> },
      { path: '/application/:id?', element: <ApplicationPage /> },
      { path: '/chat', element: <ChatPage /> },
      { path: '/interview', element: <InterviewPage /> },
      { path: '/resumes', element: <ResumesPage /> },
      { path: '/sources', element: <SourcesPage /> },
      { path: '/web-sessions', element: <WebSessionsPage /> },
      { path: '/hh-web', element: <HhWebPage /> },
      { path: '/analytics', element: <AnalyticsPage /> },
      { path: '/monitoring', element: <MonitoringPage /> },
      { path: '/notifications', element: <NotificationsPage /> },
      { path: '/settings', element: <SettingsPage /> },
      {
        element: <RequireSuperadmin />,
        children: [
          { path: '/admin/moderation', element: <AdminModerationPage /> },
          { path: '/admin/analytics', element: <AdminAnalyticsPage /> },
          { path: '/admin/tables', element: <AdminTablesPage /> },
          { path: '/admin/security', element: <AdminSecurityPage /> },
          { path: '/admin/users/:id?', element: <AdminUserPage /> },
        ],
      },
    ],
  },
  { path: '*', element: <Navigate to="/dashboard" replace /> },
]);

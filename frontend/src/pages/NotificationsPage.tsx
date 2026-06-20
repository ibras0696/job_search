import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BellSimple,
  Lightning,
  Info,
  Checks,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Tabs, Skeleton, Empty } from '@/components/ui';
import type { TabItem } from '@/components/ui';
import { useNotifications, useMarkRead, useReadAll } from '@/lib/hooks/useNotifications';
import type { Notification, NotificationType } from '@/lib/api/notifications';

// NotificationsPage - 1:1 with design/app/notifications.html (TZ §22).
// Data from GET /api/v1/notifications + POST /notifications/{id}/read + read-all.
// WS live push: basic hook wired as TODO (MOCK-MOCK live items).

// MOCK-MOCK: WS live push - replace with real useNotificationWS() hook wired to
// WS /api/v1/ws/?token=... that pushes {type, data} events.
// For now REST polling covers the list; WS hook is TODO.

const TABS: TabItem[] = [
  { id: 'all', label: 'Все' },
  { id: 'application', label: 'Отклики' },
  { id: 'ai', label: 'AI-задачи' },
  { id: 'system', label: 'Система' },
];

// ─── Tone mapping by notification type ───────────────────────────────────────

function toneForType(type: NotificationType): 'ok' | 'ac' | 'wn' | 'sy' {
  if (type === 'application') return 'ac';
  if (type === 'ai') return 'ac';
  return 'sy';
}

// ─── Icon per notification type ───────────────────────────────────────────────

function NfIcon({ type, tone }: { type: NotificationType; tone: 'ok' | 'ac' | 'wn' | 'sy' }) {
  const cls = `ic ${tone}`;
  if (type === 'application') {
    return (
      <span className={cls}>
        <BellSimple size={18} weight="duotone" />
      </span>
    );
  }
  if (type === 'ai') {
    return (
      <span className={cls}>
        <Lightning size={18} weight="duotone" />
      </span>
    );
  }
  return (
    <span className={cls}>
      <Info size={18} weight="duotone" />
    </span>
  );
}

// ─── Skeleton loading state ────────────────────────────────────────────────────

function NfSkeleton() {
  return (
    <div className="card" style={{ overflow: 'hidden' }}>
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="nf">
          <Skeleton height={38} width={38} style={{ borderRadius: 11, flexShrink: 0 }} />
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 6 }}>
            <Skeleton height={14} width="55%" />
            <Skeleton height={12} width="80%" />
            <Skeleton height={10} width="30%" />
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Single notification row ──────────────────────────────────────────────────

function NfRow({ item, onRead }: { item: Notification; onRead: (id: string) => void }) {
  const tone = toneForType(item.type);
  const cls = `nf${item.is_read ? '' : ' unread'}`;

  const timeLabel = formatTime(item.created_at);

  return (
    <div className={cls} onClick={() => !item.is_read && onRead(item.id)} style={{ cursor: item.is_read ? 'default' : 'pointer' }}>
      <NfIcon type={item.type} tone={tone} />
      <div className="body">
        <div className="tt">{item.title}</div>
        <div className="ds">{item.body}</div>
        <div className="tm">
          {timeLabel}
          {item.link && (
            <>
              {' '}
              <Link to={item.link} onClick={(e) => e.stopPropagation()}>
                Открыть
              </Link>
            </>
          )}
        </div>
      </div>
      {!item.is_read && <span className="udot" />}
    </div>
  );
}

// ─── Group notifications by day ───────────────────────────────────────────────

function groupByDay(items: Notification[]): [string, Notification[]][] {
  const map = new Map<string, Notification[]>();
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const yesterday = new Date(today);
  yesterday.setDate(yesterday.getDate() - 1);

  for (const n of items) {
    const d = new Date(n.created_at);
    d.setHours(0, 0, 0, 0);
    let label: string;
    if (d.getTime() === today.getTime()) label = 'Сегодня';
    else if (d.getTime() === yesterday.getTime()) label = 'Вчера';
    else {
      label = d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' });
    }
    const existing = map.get(label) ?? [];
    existing.push(n);
    map.set(label, existing);
  }
  return Array.from(map.entries());
}

// ─── Format time from ISO string ─────────────────────────────────────────────

function formatTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
}

// ─── MOCK-MOCK fallback data (used when API returns empty / loading error) ────
// MOCK-MOCK: replace with real data from GET /api/v1/notifications
const MOCK_MOCK_notifications: Notification[] = [
  {
    id: 'mock-1',
    type: 'application',
    title: 'Ответ работодателя',
    body: 'Яндекс ответил на ваш отклик "Senior Python Developer". Засчитано как лид.',
    is_read: false,
    link: '/application/mock-1',
    created_at: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: 'mock-2',
    type: 'application',
    title: 'Приглашение на интервью',
    body: 'VK приглашает вас на собеседование по вакансии "Backend Lead".',
    is_read: false,
    link: '/application/mock-2',
    created_at: new Date(Date.now() - 3 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: 'mock-3',
    type: 'ai',
    title: 'AI-задача завершена',
    body: 'Скоринг 24 вакансий завершён. 6 с матчем выше 85%.',
    is_read: false,
    link: '/search',
    created_at: new Date(Date.now() - 5 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: 'mock-4',
    type: 'ai',
    title: 'Автопилот отправил 12 откликов',
    body: 'Дневной лимит соблюдён, ошибок нет.',
    is_read: true,
    link: '/autopilot',
    created_at: new Date(Date.now() - 27 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: 'mock-5',
    type: 'system',
    title: 'Ключ TheirStack недействителен',
    body: 'Тест подключения вернул 401. Источник пропущен при поиске.',
    is_read: true,
    link: '/sources',
    created_at: new Date(Date.now() - 29 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: 'mock-6',
    type: 'system',
    title: 'Аккаунт активирован',
    body: 'Суперадмин одобрил вашу регистрацию. Добро пожаловать!',
    is_read: true,
    link: null,
    created_at: new Date(Date.now() - 34 * 60 * 60 * 1000).toISOString(),
  },
];

// ─── Notification list section ────────────────────────────────────────────────

function NfList({
  items,
  onRead,
}: {
  items: Notification[];
  onRead: (id: string) => void;
}) {
  if (items.length === 0) {
    return (
      <Card>
        <Empty
          title="Уведомлений нет"
          description="Здесь появятся события: ответы работодателей, итоги AI-задач, системные сообщения."
          icon={<BellSimple size={26} weight="duotone" />}
        />
      </Card>
    );
  }

  const groups = groupByDay(items);

  return (
    <Card>
      {groups.map(([day, dayItems]) => (
        <div key={day}>
          <div className="nf-day" style={{ padding: '0 18px' }}>{day}</div>
          {dayItems.map((n) => (
            <NfRow key={n.id} item={n} onRead={onRead} />
          ))}
        </div>
      ))}
    </Card>
  );
}

// ─── Root export ─────────────────────────────────────────────────────────────

export function NotificationsPage() {
  const [tab, setTab] = useState<string>('all');

  const { data: page, isLoading, isError } = useNotifications({ page_size: 50 });
  const { mutate: markRead } = useMarkRead();
  const { mutate: readAll } = useReadAll();

  // Resolve items: use API data or MOCK-MOCK fallback while API is not ready.
  // MOCK-MOCK: remove fallback once GET /api/v1/notifications is confirmed working
  const allItems: Notification[] = (isError || (!isLoading && page === null))
    ? MOCK_MOCK_notifications
    : (page?.data?.items ?? MOCK_MOCK_notifications);

  const unreadCount = allItems.filter((n) => !n.is_read).length;

  const filtered = tab === 'all'
    ? allItems
    : allItems.filter((n) => n.type === tab);

  const handleRead = (id: string) => {
    // If using mock data, do nothing (no real id to send)
    if (id.startsWith('mock-')) return;
    markRead(id);
  };

  const handleReadAll = () => {
    // If any real items exist, call API
    const hasReal = allItems.some((n) => !n.id.startsWith('mock-'));
    if (hasReal) readAll();
  };

  return (
    <>
      <PageHeader
        crumb="Лента"
        title="Уведомления"
        sub={unreadCount > 0 ? `${unreadCount} непрочитанных` : 'Все прочитано'}
        actions={
          <button
            className="btn btn-ghost btn-sm"
            onClick={handleReadAll}
            disabled={unreadCount === 0}
          >
            <Checks size={15} weight="bold" />
            Прочитать все
          </button>
        }
      />

      <div className="nf-wrap">
        <div style={{ width: 'max-content', marginBottom: 18 }}>
          <Tabs items={TABS} active={tab} onChange={setTab} />
        </div>

        {isLoading ? (
          <NfSkeleton />
        ) : (
          <NfList items={filtered} onRead={handleRead} />
        )}
      </div>
    </>
  );
}

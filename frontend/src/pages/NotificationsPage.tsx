import { useState } from 'react';
import {
  BellSimple,
  Lightning,
  Info,
  Checks,
  Shield,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Tabs, Skeleton, Empty } from '@/components/ui';
import type { TabItem } from '@/components/ui';
import { useNotifications, useMarkRead, useReadAll, useNotificationsWs } from '@/lib/hooks/useNotifications';
import type { Notification, NotificationType } from '@/lib/api/notifications';

// NotificationsPage - wired to live backend:
// GET /notifications -> [{id,type,title,body,payload,is_read,created_at}]
// POST /notifications/{id}/read
// POST /notifications/read-all -> {count}
// WS /notifications/ws -> live push via useNotificationsWs()
// Empty state shown when list is [].

const TABS: TabItem[] = [
  { id: 'all', label: 'Все' },
  { id: 'application', label: 'Отклики' },
  { id: 'ai', label: 'AI-задачи' },
  { id: 'moderation', label: 'Модерация' },
  { id: 'system', label: 'Система' },
];

// ─── Tab filter logic ─────────────────────────────────────────────────────────

function matchesTab(n: Notification, tab: string): boolean {
  if (tab === 'all') return true;
  if (tab === 'application') return n.type === 'application.status_changed';
  if (tab === 'ai') return n.type === 'ai.task_done';
  if (tab === 'moderation') return n.type === 'moderation.new' || n.type === 'moderation.decided';
  if (tab === 'system') return n.type === 'system.alert';
  return false;
}

// ─── Tone mapping by notification type ───────────────────────────────────────

function toneForType(type: NotificationType): 'ok' | 'ac' | 'wn' | 'sy' {
  if (type === 'application.status_changed') return 'ac';
  if (type === 'ai.task_done') return 'ac';
  if (type === 'moderation.new' || type === 'moderation.decided') return 'wn';
  return 'sy';
}

// ─── Icon per notification type ───────────────────────────────────────────────

function NfIcon({ type, tone }: { type: NotificationType; tone: 'ok' | 'ac' | 'wn' | 'sy' }) {
  const cls = `ic ${tone}`;
  if (type === 'application.status_changed') {
    return <span className={cls}><BellSimple size={18} weight="duotone" /></span>;
  }
  if (type === 'ai.task_done') {
    return <span className={cls}><Lightning size={18} weight="duotone" /></span>;
  }
  if (type === 'moderation.new' || type === 'moderation.decided') {
    return <span className={cls}><Shield size={18} weight="duotone" /></span>;
  }
  return <span className={cls}><Info size={18} weight="duotone" /></span>;
}

// ─── Skeleton loading state ───────────────────────────────────────────────────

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

// ─── Format time from ISO string ─────────────────────────────────────────────

function formatTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
}

// ─── Single notification row ──────────────────────────────────────────────────

function NfRow({ item, onRead }: { item: Notification; onRead: (id: string) => void }) {
  const tone = toneForType(item.type);
  const cls = `nf${item.is_read ? '' : ' unread'}`;
  const timeLabel = formatTime(item.created_at);

  return (
    <div
      className={cls}
      onClick={() => !item.is_read && onRead(item.id)}
      style={{ cursor: item.is_read ? 'default' : 'pointer' }}
    >
      <NfIcon type={item.type} tone={tone} />
      <div className="body">
        <div className="tt">{item.title}</div>
        <div className="ds">{item.body}</div>
        <div className="tm">{timeLabel}</div>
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

// ─── Notification list section ────────────────────────────────────────────────

function NfList({ items, onRead }: { items: Notification[]; onRead: (id: string) => void }) {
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

  useNotificationsWs();

  const { data: resp, isLoading } = useNotifications();
  const { mutate: markRead } = useMarkRead();
  const { mutate: readAll } = useReadAll();

  // Real flat array from API; empty state when [].
  const allItems: Notification[] = resp?.data ?? [];

  const unreadCount = allItems.filter((n) => !n.is_read).length;

  const filtered = allItems.filter((n) => matchesTab(n, tab));

  const handleRead = (id: string) => {
    markRead(id);
  };

  const handleReadAll = () => {
    if (unreadCount > 0) readAll();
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

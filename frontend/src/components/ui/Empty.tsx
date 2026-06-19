import { Tray } from '@phosphor-icons/react';
import type { ReactNode } from 'react';

// Maps to .empty / .empty-icon in base.css. One of the three mandatory list
// states (loading / empty / error) per TZ §13.3.

export function Empty({
  title,
  description,
  icon,
  action,
}: {
  title: ReactNode;
  description?: ReactNode;
  icon?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="empty">
      <div className="empty-icon">{icon ?? <Tray />}</div>
      <h4>{title}</h4>
      {description ? <p>{description}</p> : null}
      {action}
    </div>
  );
}

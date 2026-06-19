import type { ReactNode } from 'react';
import { cn } from './cn';

// Maps to .tabs / .tab in base.css.

export interface TabItem {
  id: string;
  label: ReactNode;
}

export function Tabs({
  items,
  active,
  onChange,
}: {
  items: TabItem[];
  active: string;
  onChange: (id: string) => void;
}) {
  return (
    <div className="tabs" role="tablist">
      {items.map((it) => (
        <button
          key={it.id}
          role="tab"
          aria-selected={it.id === active}
          className={cn('tab', it.id === active && 'act')}
          onClick={() => onChange(it.id)}
        >
          {it.label}
        </button>
      ))}
    </div>
  );
}

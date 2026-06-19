import type { ReactNode } from 'react';
import { cn } from './cn';

// Maps to .badge variants in base.css.

type Tone = 'blue' | 'green' | 'warn' | 'red' | 'faint';

const TONE_CLASS: Record<Tone, string> = {
  blue: 'badge-blue',
  green: 'badge-green',
  warn: 'badge-warn',
  red: 'badge-red',
  faint: 'badge-faint',
};

export function Badge({
  tone = 'faint',
  dot = false,
  children,
}: {
  tone?: Tone;
  dot?: boolean;
  children: ReactNode;
}) {
  return (
    <span className={cn('badge', TONE_CLASS[tone])}>
      {dot ? <span className="dot" /> : null}
      {children}
    </span>
  );
}

import type { ReactNode } from 'react';
import { cn } from './cn';

// Maps to .chip in base.css.

export function Chip({ className, children }: { className?: string; children: ReactNode }) {
  return <span className={cn('chip', className)}>{children}</span>;
}

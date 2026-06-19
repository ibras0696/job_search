import { cn } from './cn';

// Maps to .av / .av-sm / .av-lg in base.css.

type Size = 'sm' | 'md' | 'lg';
const SIZE_CLASS: Record<Size, string> = { sm: 'av-sm', md: '', lg: 'av-lg' };

export function Avatar({ initials, size = 'md' }: { initials: string; size?: Size }) {
  return <span className={cn('av', SIZE_CLASS[size])}>{initials}</span>;
}

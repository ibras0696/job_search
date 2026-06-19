import { cn } from './cn';

// Maps to .skel in base.css. The loading state for lists (TZ §13.3).

export function Skeleton({
  width = '100%',
  height = 16,
  className,
}: {
  width?: number | string;
  height?: number | string;
  className?: string;
}) {
  return <div className={cn('skel', className)} style={{ width, height }} />;
}

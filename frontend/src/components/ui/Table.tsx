import type { ReactNode } from 'react';
import { cn } from './cn';

// Maps to .table-wrap / .table in base.css.

export function Table({
  columns,
  className,
  children,
}: {
  columns: ReactNode[];
  className?: string;
  children: ReactNode;
}) {
  return (
    <div className="table-wrap">
      <table className={cn('table', className)}>
        <thead>
          <tr>
            {columns.map((c, i) => (
              <th key={i}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

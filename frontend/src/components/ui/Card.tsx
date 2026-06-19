import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from './cn';

// Maps to .card / .card-head / .card-body / .card-foot in base.css.

export function Card({ className, children, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn('card', className)} {...rest}>
      {children}
    </div>
  );
}

export function CardHead({
  title,
  actions,
  className,
}: {
  title: ReactNode;
  actions?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn('card-head', className)}>
      <h3>{title}</h3>
      {actions}
    </div>
  );
}

export function CardBody({ className, children, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn('card-body', className)} {...rest}>
      {children}
    </div>
  );
}

export function CardFoot({ className, children, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn('card-foot', className)} {...rest}>
      {children}
    </div>
  );
}

import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from './cn';

// Maps to .btn variants in base.css (primary/secondary/ghost/danger/ok + sm/lg).

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'ok';
type Size = 'md' | 'sm' | 'lg';

const VARIANT_CLASS: Record<Variant, string> = {
  primary: 'btn-primary',
  secondary: 'btn-secondary',
  ghost: 'btn-ghost',
  danger: 'btn-danger',
  ok: 'btn-ok',
};

const SIZE_CLASS: Record<Size, string> = { md: '', sm: 'btn-sm', lg: 'btn-lg' };

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  /** Renders the in-button circular icon wrap from base.css. */
  trailingIcon?: ReactNode;
}

export function Button({
  variant = 'primary',
  size = 'md',
  trailingIcon,
  className,
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      className={cn('btn', VARIANT_CLASS[variant], SIZE_CLASS[size], className)}
      {...rest}
    >
      {children}
      {trailingIcon ? <span className="btn-icon-wrap">{trailingIcon}</span> : null}
    </button>
  );
}

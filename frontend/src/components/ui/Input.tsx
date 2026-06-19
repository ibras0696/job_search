import type {
  InputHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
  TextareaHTMLAttributes,
} from 'react';
import { cn } from './cn';

// Maps to .input-wrap / .input / .input-label / .input-icon in base.css.

interface FieldShell {
  label?: string;
  icon?: ReactNode;
}

export function Input({
  label,
  icon,
  className,
  ...rest
}: FieldShell & InputHTMLAttributes<HTMLInputElement>) {
  const field = (
    <input className={cn('input', className)} {...rest} />
  );
  return (
    <div className="input-wrap">
      {label ? <label className="input-label">{label}</label> : null}
      {icon ? (
        <div className="input-icon-wrap">
          <span className="input-icon">{icon}</span>
          {field}
        </div>
      ) : (
        field
      )}
    </div>
  );
}

export function Select({
  label,
  className,
  children,
  ...rest
}: FieldShell & SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <div className="input-wrap">
      {label ? <label className="input-label">{label}</label> : null}
      <select className={cn('input', className)} {...rest}>
        {children}
      </select>
    </div>
  );
}

export function Textarea({
  label,
  className,
  ...rest
}: FieldShell & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <div className="input-wrap">
      {label ? <label className="input-label">{label}</label> : null}
      <textarea className={cn('input', className)} {...rest} />
    </div>
  );
}

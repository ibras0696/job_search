import type { ReactNode } from 'react';

// Maps to .top / .crumb / .sub in base.css - the standard page header.

export function PageHeader({
  crumb,
  title,
  sub,
  actions,
}: {
  crumb?: string;
  title: string;
  sub?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="top">
      <div>
        {crumb ? <div className="crumb">{crumb}</div> : null}
        <h1>{title}</h1>
        {sub ? <div className="sub">{sub}</div> : null}
      </div>
      {actions ? <div className="tactions">{actions}</div> : null}
    </div>
  );
}

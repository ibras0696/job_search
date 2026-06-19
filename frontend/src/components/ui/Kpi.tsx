import type { ReactNode } from 'react';
import { Card } from './Card';

// Maps to .kpi / .kpi-label / .kpi-ic / .kpi-val / .kpi-sub in base.css.

export function Kpi({
  label,
  value,
  icon,
  sub,
}: {
  label: ReactNode;
  value: ReactNode;
  icon?: ReactNode;
  sub?: ReactNode;
}) {
  return (
    <Card className="kpi">
      <div className="kpi-label">
        {icon ? <span className="kpi-ic">{icon}</span> : null}
        {label}
      </div>
      <div className="kpi-val">{value}</div>
      {sub ? <div className="kpi-sub">{sub}</div> : null}
    </Card>
  );
}

import { cn } from './cn';

// Maps to .score (high/mid/low) in base.css. Thresholds match the design intent.

export function Score({ value }: { value: number }) {
  const tier = value >= 70 ? 'score-high' : value >= 40 ? 'score-mid' : 'score-low';
  return <span className={cn('score', tier)}>{value}</span>;
}

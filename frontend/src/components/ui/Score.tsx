// Circular score ring — SVG donut that fills by value (0-100).

const R = 14;
const CIRC = 2 * Math.PI * R;

export function Score({ value }: { value: number }) {
  const tier = value >= 70 ? 'score-high' : value >= 40 ? 'score-mid' : 'score-low';
  const fill = CIRC * (1 - value / 100);
  return (
    <span className={`score-ring ${tier}`} title={`${value}%`}>
      <svg width="36" height="36" viewBox="0 0 36 36">
        <circle cx="18" cy="18" r={R} className="score-track" />
        <circle
          cx="18"
          cy="18"
          r={R}
          className="score-fill"
          strokeDasharray={CIRC}
          strokeDashoffset={fill}
        />
      </svg>
      <span className="score-val">{value}</span>
    </span>
  );
}

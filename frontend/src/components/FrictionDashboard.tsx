import type { FrictionSignal, Severity } from '../api/behavior';
import FrictionPoint from './FrictionPoint';

const SEVERITY_RANK: Record<Severity, number> = {
  high: 3,
  medium: 2,
  low: 1,
};

const SCORE_COLORS: Record<Severity, string> = {
  low: '#16a34a',
  medium: '#f59e0b',
  high: '#dc2626',
};

export function scoreSeverity(score: number): Severity {
  if (score >= 0.6) return 'high';
  if (score >= 0.3) return 'medium';
  return 'low';
}

export function topFrictionPoints(
  points: FrictionSignal[],
  limit = 5,
): FrictionSignal[] {
  return [...points]
    .sort(
      (a, b) =>
        SEVERITY_RANK[b.severity] - SEVERITY_RANK[a.severity] ||
        b.count - a.count,
    )
    .slice(0, limit);
}

export default function FrictionDashboard({
  score,
  points,
}: {
  score: number;
  points: FrictionSignal[];
}) {
  const severity = scoreSeverity(score);
  const top = topFrictionPoints(points);

  return (
    <div data-testid="friction-dashboard">
      <div>
        <span>Friction score </span>
        <strong
          data-testid="friction-score-value"
          data-score-severity={severity}
          style={{ color: SCORE_COLORS[severity] }}
        >
          {Math.round(score * 100)}%
        </strong>
      </div>
      {top.length === 0 ? (
        <p>No friction detected.</p>
      ) : (
        <ul aria-label="Top friction points" style={{ paddingLeft: '1rem' }}>
          {top.map((point) => (
            <FrictionPoint
              key={`${point.type}:${point.context}`}
              point={point}
            />
          ))}
        </ul>
      )}
    </div>
  );
}

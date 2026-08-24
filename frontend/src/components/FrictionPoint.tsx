import type { CSSProperties } from 'react';
import type { FrictionSignal, Severity } from '../api/behavior';

const BADGE_STYLES: Record<Severity, CSSProperties> = {
  low: { backgroundColor: '#e2e8f0', color: '#334155' },
  medium: { backgroundColor: '#f59e0b', color: '#ffffff' },
  high: { backgroundColor: '#dc2626', color: '#ffffff' },
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span
      className="severity-badge"
      data-severity={severity}
      style={{
        ...BADGE_STYLES[severity],
        borderRadius: '0.25rem',
        fontSize: '0.75rem',
        fontWeight: 600,
        padding: '0.125rem 0.5rem',
        textTransform: 'uppercase',
      }}
    >
      {severity}
    </span>
  );
}

export default function FrictionPoint({ point }: { point: FrictionSignal }) {
  return (
    <li data-testid={`friction-${point.type}`}>
      <SeverityBadge severity={point.severity} />{' '}
      <strong>{point.type.replace(/_/g, ' ')}</strong>
      <div>
        observed {point.count}x (threshold {point.threshold})
      </div>
      <p>{point.context}</p>
      {point.recommendation_hint && (
        <p data-testid="friction-hint">{point.recommendation_hint}</p>
      )}
    </li>
  );
}

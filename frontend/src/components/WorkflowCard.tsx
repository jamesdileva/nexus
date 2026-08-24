import type { CSSProperties } from 'react';
import type { Workflow } from '../api/behavior';
import WorkflowTimeline from './WorkflowTimeline';

export type ConfidenceTone = 'green' | 'yellow' | 'gray';

const BADGE_STYLES: Record<ConfidenceTone, CSSProperties> = {
  green: { backgroundColor: '#16a34a', color: '#ffffff' },
  yellow: { backgroundColor: '#f59e0b', color: '#ffffff' },
  gray: { backgroundColor: '#e2e8f0', color: '#334155' },
};

const BADGE_BASE: CSSProperties = {
  borderRadius: '0.25rem',
  fontSize: '0.75rem',
  fontWeight: 600,
  padding: '0.125rem 0.5rem',
  textTransform: 'uppercase',
};

export function confidenceTone(confidence: number): ConfidenceTone {
  if (confidence >= 0.8) {
    return 'green';
  }
  if (confidence >= 0.6) {
    return 'yellow';
  }
  return 'gray';
}

export function consistencyPercent(consistency: number): number {
  const pct = Math.round(consistency * 100);
  return Math.min(100, Math.max(0, pct));
}

export function ConfidenceBadge({ confidence }: { confidence: number }) {
  const tone = confidenceTone(confidence);
  return (
    <span
      className="confidence-badge"
      data-testid="confidence-badge"
      data-tone={tone}
      style={{ ...BADGE_BASE, ...BADGE_STYLES[tone] }}
    >
      {Math.round(confidence * 100)}%
    </span>
  );
}

interface WorkflowCardProps {
  workflow: Workflow;
}

export default function WorkflowCard({ workflow }: WorkflowCardProps) {
  const consistency = consistencyPercent(workflow.consistency);
  return (
    <article
      data-testid={`workflow-${workflow.id}`}
      aria-label={`Workflow ${workflow.name}`}
    >
      <h3 style={{ margin: '0 0 0.25rem' }}>
        {workflow.name} <ConfidenceBadge confidence={workflow.confidence} />
      </h3>
      <WorkflowTimeline sequence={workflow.sequence} />
      <div>
        Seen {workflow.frequency}x ·{' '}
        <span aria-label={`Consistency for ${workflow.name}`}>
          {consistency}% consistent
        </span>
      </div>
      <div
        role="presentation"
        style={{
          width: '100%',
          maxWidth: '20rem',
          height: '0.5rem',
          borderRadius: '0.25rem',
          backgroundColor: '#e2e8f0',
        }}
      >
        <div
          data-testid="consistency-bar"
          role="presentation"
          style={{
            width: `${consistency}%`,
            height: '100%',
            borderRadius: '0.25rem',
            backgroundColor: '#2563eb',
          }}
        />
      </div>
    </article>
  );
}

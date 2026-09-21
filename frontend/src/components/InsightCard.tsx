import type { CSSProperties } from 'react';
import type { InsightCategory, InsightData } from '../api/analysis';

const CATEGORY_STYLES: Record<InsightCategory, CSSProperties> = {
  app_idea: { backgroundColor: '#2563eb', color: '#ffffff' },
  automation: { backgroundColor: '#059669', color: '#ffffff' },
  workflow_improvement: { backgroundColor: '#7c3aed', color: '#ffffff' },
};

const CATEGORY_LABELS: Record<InsightCategory, string> = {
  app_idea: 'App Idea',
  automation: 'Automation',
  workflow_improvement: 'Workflow Improvement',
};

export function CategoryBadge({ category }: { category: InsightCategory }) {
  return (
    <span
      className="category-badge"
      data-category={category}
      style={{
        ...CATEGORY_STYLES[category],
        borderRadius: '0.25rem',
        fontSize: '0.75rem',
        fontWeight: 600,
        padding: '0.125rem 0.5rem',
        textTransform: 'uppercase',
      }}
    >
      {CATEGORY_LABELS[category]}
    </span>
  );
}

const NEW_BADGE_WINDOW_MS = 24 * 60 * 60 * 1000;

export function isFreshInsight(createdAt: string): boolean {
  const created = Date.parse(createdAt);
  if (Number.isNaN(created)) {
    return false;
  }
  return Date.now() - created < NEW_BADGE_WINDOW_MS;
}

export default function InsightCard({ insight }: { insight: InsightData }) {
  return (
    <article data-testid={`insight-${insight.id}`}>
      <CategoryBadge category={insight.category} />
      {insight.predictive && (
        <span
          data-testid={`insight-predictive-${insight.id}`}
          style={{
            backgroundColor: '#f59e0b',
            color: '#ffffff',
            borderRadius: '0.25rem',
            fontSize: '0.75rem',
            fontWeight: 600,
            padding: '0.125rem 0.5rem',
            marginLeft: '0.25rem',
            textTransform: 'uppercase',
          }}
        >
          Predicted
        </span>
      )}
      {isFreshInsight(insight.created_at) && (
        <span
          data-testid={`insight-fresh-${insight.id}`}
          style={{
            backgroundColor: '#16a34a',
            color: '#ffffff',
            borderRadius: '0.25rem',
            fontSize: '0.75rem',
            fontWeight: 600,
            padding: '0.125rem 0.5rem',
            marginLeft: '0.25rem',
            textTransform: 'uppercase',
          }}
        >
          New
        </span>
      )}
      <h3>{insight.title}</h3>
      <p>{insight.description}</p>
      {insight.confidence !== undefined && insight.confidence > 0 && (
        <p data-testid="insight-confidence">
          Confidence: {Math.round(insight.confidence * 100)}%
        </p>
      )}
      {insight.evidence_ref.length > 0 && (
        <>
          <div>evidence:</div>
          <ul data-testid="insight-evidence">
            {insight.evidence_ref.map((ref) => (
              <li key={ref}>{ref.replace(/_/g, ' ')}</li>
            ))}
          </ul>
        </>
      )}
    </article>
  );
}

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

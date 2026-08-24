import type { CSSProperties } from 'react';
import type { RecommendationData } from '../api/recommendations';

const EVIDENCE_SUMMARY_ITEMS = 3;

export function ConfidenceBadge({ confidence }: { confidence: number }) {
  const level =
    confidence >= 0.8 ? 'high' : confidence >= 0.5 ? 'medium' : 'low';
  const color =
    level === 'high' ? '#059669' : level === 'medium' ? '#d97706' : '#dc2626';
  const style: CSSProperties = {
    backgroundColor: color,
    color: '#ffffff',
    borderRadius: '0.25rem',
    fontSize: '0.75rem',
    fontWeight: 600,
    padding: '0.125rem 0.5rem',
    textTransform: 'uppercase',
  };
  return (
    <span
      className="confidence-badge"
      data-confidence={level}
      style={style}
      title={`Confidence ${Math.round(confidence * 100)}%`}
    >
      {Math.round(confidence * 100)}%
    </span>
  );
}

export default function RecommendationCard({
  recommendation,
  onOpen,
}: {
  recommendation: RecommendationData;
  onOpen?: (id: string) => void;
}) {
  const extraEvidence = recommendation.evidence.length - EVIDENCE_SUMMARY_ITEMS;
  return (
    <article data-testid={`recommendation-${recommendation.id}`}>
      <span
        data-testid={`category-${recommendation.id}`}
        style={{
          border: '1px solid #6b7280',
          borderRadius: '0.25rem',
          fontSize: '0.75rem',
          padding: '0.125rem 0.5rem',
        }}
      >
        {recommendation.category}
      </span>{' '}
      <ConfidenceBadge confidence={recommendation.confidence} />
      <h3>
        {onOpen ? (
          <button type="button" onClick={() => onOpen(recommendation.id)}>
            {recommendation.title}
          </button>
        ) : (
          recommendation.title
        )}
      </h3>
      <p>{recommendation.description}</p>
      {recommendation.evidence.length > 0 && (
        <>
          <div>evidence:</div>
          <ul data-testid={`evidence-summary-${recommendation.id}`}>
            {recommendation.evidence
              .slice(0, EVIDENCE_SUMMARY_ITEMS)
              .map((item) => (
                <li key={String(item)}>{String(item)}</li>
              ))}
            {extraEvidence > 0 && (
              <li>+{extraEvidence} more in detail view</li>
            )}
          </ul>
        </>
      )}
    </article>
  );
}

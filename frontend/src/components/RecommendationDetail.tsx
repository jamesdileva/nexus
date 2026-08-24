import { useState } from 'react';
import type { RecommendationData } from '../api/recommendations';
import FeedbackButtons from './FeedbackButtons';
import { ConfidenceBadge } from './RecommendationCard';
import { useSubmitFeedback } from '../hooks/useRecommendations';

export default function RecommendationDetail({
  recommendation,
  onClose,
}: {
  recommendation: RecommendationData;
  onClose?: () => void;
}) {
  const submitFeedback = useSubmitFeedback();
  const [submittedRating, setSubmittedRating] = useState<string | null>(null);

  const handleSubmit = (
    rating: 'useful' | 'not_useful' | 'ignore',
    comment?: string,
  ) => {
    setSubmittedRating(rating);
    submitFeedback.mutate({ id: recommendation.id, rating, comment });
  };

  return (
    <section data-testid={`recommendation-detail-${recommendation.id}`}>
      <h2>
        {recommendation.title}{' '}
        <ConfidenceBadge confidence={recommendation.confidence} />
      </h2>
      <p>{recommendation.description}</p>
      <p>
        Category: <strong>{recommendation.category}</strong>
      </p>
      <p>
        Potential benefit: <strong>{recommendation.potential_benefit}</strong>
      </p>

      <h3>Evidence</h3>
      {recommendation.evidence.length === 0 ? (
        <p>No evidence recorded for this recommendation.</p>
      ) : (
        <ul data-testid="detail-evidence">
          {recommendation.evidence.map((item) => (
            <li key={String(item)}>{String(item)}</li>
          ))}
        </ul>
      )}

      <h3>Similar tools</h3>
      <p>Coming soon — local tool catalog not yet available.</p>

      <h3>Feedback</h3>
      {submittedRating && !submitFeedback.isError ? (
        <p role="status">
          Feedback "{submittedRating}" recorded
          {submitFeedback.isSuccess ? ' and status updated' : ''}.
        </p>
      ) : (
        <FeedbackButtons
          recommendationId={recommendation.id}
          onSubmit={handleSubmit}
          disabled={submitFeedback.isPending}
        />
      )}
      {submitFeedback.isError && (
        <p role="alert">Could not submit feedback. Is the backend running?</p>
      )}

      {onClose && (
        <button type="button" onClick={onClose}>
          Back to list
        </button>
      )}
    </section>
  );
}

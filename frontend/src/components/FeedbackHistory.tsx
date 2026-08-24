import type { FeedbackRating } from '../api/recommendations';
import { useFeedbackHistory } from '../hooks/useRecommendations';

const RATING_LABELS: Record<FeedbackRating, string> = {
  useful: 'Useful',
  not_useful: 'Not useful',
  ignore: 'Ignored',
};

function formatRatedAt(iso: string) {
  return new Date(iso).toLocaleString();
}

export default function FeedbackHistory() {
  const history = useFeedbackHistory();

  return (
    <section aria-labelledby="feedback-history-heading">
      <h2 id="feedback-history-heading">Feedback history</h2>

      {history.isLoading && <p role="status">Loading feedback…</p>}
      {history.isError && (
        <p role="alert">
          Could not load feedback history. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}

      {history.data && history.data.entries.length === 0 && (
        <p>No feedback recorded yet.</p>
      )}

      {history.data && history.data.entries.length > 0 && (
        <>
          <p data-testid="feedback-count">
            {history.data.entries.length} rating
            {history.data.entries.length === 1 ? '' : 's'} recorded
          </p>
          <ul aria-label="Feedback entries" style={{ listStyle: 'none', padding: 0 }}>
            {history.data.entries.map((entry) => (
              <li
                key={entry.id}
                data-testid={`feedback-${entry.id}`}
                style={{ marginBottom: '0.5rem' }}
              >
                <strong>{entry.recommendation_title}</strong>{' '}
                <span>({entry.category})</span>{' '}
                <span data-testid={`rating-${entry.id}`}>
                  {RATING_LABELS[entry.rating]}
                </span>
                {entry.comment && <p>“{entry.comment}”</p>}
                <small>Rated {formatRatedAt(entry.created_at)}</small>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

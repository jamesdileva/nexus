import { useState } from 'react';
import type { FeedbackRating } from '../api/recommendations';
import { FEEDBACK_RATING_OPTIONS } from '../api/recommendations';

const RATING_LABELS: Record<FeedbackRating, string> = {
  useful: 'Useful',
  not_useful: 'Not Useful',
  ignore: 'Ignore',
};

export default function FeedbackButtons({
  recommendationId,
  onSubmit,
  disabled,
}: {
  recommendationId: string;
  onSubmit: (rating: FeedbackRating, comment?: string) => void;
  disabled?: boolean;
}) {
  const [comment, setComment] = useState('');
  return (
    <div data-testid={`feedback-${recommendationId}`}>
      {FEEDBACK_RATING_OPTIONS.map((rating) => (
        <button
          key={rating}
          type="button"
          data-rating={rating}
          disabled={disabled}
          onClick={() => {
            onSubmit(rating, comment ? comment : undefined);
            setComment('');
          }}
        >
          {RATING_LABELS[rating]}
        </button>
      ))}
      <label>
        Comment (optional){' '}
        <input
          type="text"
          value={comment}
          onChange={(event) => setComment(event.target.value)}
        />
      </label>
    </div>
  );
}

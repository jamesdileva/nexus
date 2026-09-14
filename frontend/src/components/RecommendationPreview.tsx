import { Link } from 'react-router-dom';
import type { RecommendationData } from '../api/recommendations';
import RecommendationCard from './RecommendationCard';

interface RecommendationPreviewProps {
  recommendations: RecommendationData[];
  totalNew?: number;
}

const PREVIEW_LIMIT = 3;

export default function RecommendationPreview({
  recommendations,
  totalNew,
}: RecommendationPreviewProps) {
  if (recommendations.length === 0) {
    return (
      <p>
        No recommendations yet. Descriptive insights appear as soon as data is
        collected; prescriptive recommendations unlock once the observation
        period completes — or run Generate now on the Recommendations page.
      </p>
    );
  }
  const preview = recommendations.slice(0, PREVIEW_LIMIT);
  return (
    <>
      <p>
        <Link to="/recommendations">View all ({totalNew ?? preview.length})</Link>
      </p>
      <ul
        aria-label="Latest recommendations"
        style={{ listStyle: 'none', padding: 0 }}
      >
        {preview.map((rec) => (
          <li key={rec.id}>
            <RecommendationCard recommendation={rec} />
          </li>
        ))}
      </ul>
    </>
  );
}

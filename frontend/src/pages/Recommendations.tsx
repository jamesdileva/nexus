import { useMemo, useState } from 'react';
import { apiErrorDetail, isTimeoutError, TIMEOUT_MESSAGE } from '../api/behavior';
import type { RecommendationStatus } from '../api/recommendations';
import {
  RECOMMENDATION_STATUS_OPTIONS,
} from '../api/recommendations';
import RecommendationCard from '../components/RecommendationCard';
import RecommendationDetail from '../components/RecommendationDetail';
import { useBuildBehaviorProfile } from '../hooks/useBehavior';
import {
  useGenerateRecommendations,
  useRecommendation,
  useRecommendations,
} from '../hooks/useRecommendations';
import { useOnboardingStatus } from '../hooks/useOnboarding';
import { useRecommendationContext } from '../contexts/RecommendationContext';

const MIN_CONFIDENCE_OPTIONS = [0, 0.5, 0.8];

export default function Recommendations() {
  const [statusFilter, setStatusFilter] = useState<
    RecommendationStatus | 'all'
  >('all');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [minConfidence, setMinConfidence] = useState(0);
  const { selectedId, select } = useRecommendationContext();
  const query = useRecommendations(
    statusFilter === 'all' ? undefined : statusFilter,
  );
  const detail = useRecommendation(selectedId);
  const onboarding = useOnboardingStatus();
  const generate = useGenerateRecommendations();
  const buildProfile = useBuildBehaviorProfile();

  const categories = useMemo(() => {
    const seen = new Set<string>();
    for (const rec of query.data?.recommendations ?? []) {
      seen.add(rec.category);
    }
    return [...seen].sort();
  }, [query.data]);

  const visible = useMemo(
    () =>
      (query.data?.recommendations ?? []).filter(
        (rec) =>
          (categoryFilter === 'all' || rec.category === categoryFilter) &&
          rec.confidence >= minConfidence,
      ),
    [query.data, categoryFilter, minConfidence],
  );

  return (
    <section aria-labelledby="recommendations-heading">
      <h1 id="recommendations-heading">Recommendations</h1>

      {onboarding.data && !onboarding.data.observation_complete && (
        <p data-testid="observation-gate-note">
          Still observing — Day{' '}
          {(onboarding.data.observation_elapsed_days ?? 0) + 1} of{' '}
          {onboarding.data.observation_days ?? 7} (
          {onboarding.data.observation_days_remaining} days remaining,{' '}
          {onboarding.data.event_count ?? 0} events so far). Descriptive
          insights are already visible on the Insights page; prescriptive
          recommendations unlock automatically, or generate a preview now.
        </p>
      )}

      <button
        type="button"
        data-testid="build-profile"
        disabled={buildProfile.isPending}
        onClick={() => buildProfile.mutate()}
      >
        Build/refresh profile
      </button>
      {buildProfile.isPending && (
        <p data-testid="build-pending">Building behavior profile…</p>
      )}
      {buildProfile.isError && (
        <p data-testid="build-error" role="alert">
          {apiErrorDetail(buildProfile.error) ??
            'Profile build failed. Is the backend running on 127.0.0.1:8000?'}
        </p>
      )}
      {buildProfile.isSuccess && (
        <p data-testid="build-result">Profile rebuilt from collected activity.</p>
      )}
      <button
        type="button"
        data-testid="generate-recommendations"
        disabled={generate.isPending}
        onClick={() => generate.mutate()}
      >
        Generate now
      </button>
      {generate.isPending && (
        <p data-testid="generate-pending">Generating recommendations…</p>
      )}
      {generate.isError && (
        <p data-testid="generate-error" role="alert">
          {isTimeoutError(generate.error)
            ? TIMEOUT_MESSAGE
            : (apiErrorDetail(generate.error) ??
              'Recommendation generation failed. Build a behavior profile first (collect activity), then retry.')}
        </p>
      )}
      {generate.isSuccess && (
        <p data-testid="generate-result">
          Generated {generate.data.generated} recommendation
          {generate.data.generated === 1 ? '' : 's'}.
        </p>
      )}

      <fieldset>
        <legend>Filters</legend>
        <label>
          Status{' '}
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(event) =>
              setStatusFilter(event.target.value as RecommendationStatus | 'all')
            }
          >
            <option value="all">All</option>
            {RECOMMENDATION_STATUS_OPTIONS.map((status) => (
              <option key={status} value={status}>
                {status}
              </option>
            ))}
          </select>
        </label>
        <label>
          Category{' '}
          <select
            aria-label="Filter by category"
            value={categoryFilter}
            onChange={(event) => setCategoryFilter(event.target.value)}
          >
            <option value="all">All</option>
            {categories.map((category) => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>
        </label>
        <label>
          Min confidence{' '}
          <select
            aria-label="Filter by minimum confidence"
            value={minConfidence}
            onChange={(event) => setMinConfidence(Number(event.target.value))}
          >
            {MIN_CONFIDENCE_OPTIONS.map((value) => (
              <option key={value} value={value}>
                {value === 0 ? 'any' : `${Math.round(value * 100)}%+`}
              </option>
            ))}
          </select>
        </label>
      </fieldset>

      {selectedId && detail.data && (
        <RecommendationDetail
          recommendation={detail.data}
          onClose={() => select(null)}
        />
      )}

      {query.isLoading && <p role="status">Loading recommendations…</p>}
      {query.isError && (
        <p role="alert">
          Could not load recommendations. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}

      {!selectedId &&
        query.data &&
        (visible.length === 0 ? (
          <p>
            No recommendations yet. If the observation period is still running,
            check back later — progress is saved across restarts. You can also
            run Generate now for a preview from current data.
          </p>
        ) : (
          <>
            {query.data.total_new > 0 && (
              <p data-testid="total-new">
                {query.data.total_new} new recommendation
                {query.data.total_new === 1 ? '' : 's'}
              </p>
            )}
            <ul aria-label="Recommendations" style={{ listStyle: 'none', padding: 0 }}>
              {visible.map((rec) => (
                <li key={rec.id}>
                  <RecommendationCard
                    recommendation={rec}
                    onOpen={(id) => select(id)}
                  />
                </li>
              ))}
            </ul>
          </>
        ))}
    </section>
  );
}

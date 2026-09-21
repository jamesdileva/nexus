import { useEffect } from 'react';
import AIStatusIndicator from '../components/AIStatusIndicator';
import CollapsibleSection from '../components/CollapsibleSection';
import FrictionGroup, { groupFriction } from '../components/FrictionGroup';
import InsightCard from '../components/InsightCard';
import InterestTag from '../components/InterestTag';
import KnowledgeGraphPreview from '../components/KnowledgeGraphPreview';
import { apiErrorDetail, isTimeoutError, TIMEOUT_MESSAGE } from '../api/behavior';
import { useBehaviorContext } from '../contexts/BehaviorContext';
import {
  useBehaviorProfile,
  useBuildBehaviorProfile,
  useFrictionPoints,
  useWorkflows,
} from '../hooks/useBehavior';
import {
  useGenerateInsights,
  useGeneratePredictions,
  useInsights,
  usePredictiveInsights,
} from '../hooks/useInsights';
import { useOnboardingStatus } from '../hooks/useOnboarding';

export default function Insights() {
  const profile = useBehaviorProfile();
  const friction = useFrictionPoints();
  const workflows = useWorkflows();
  const history = useInsights();
  const predictions = usePredictiveInsights();
  const generate = useGeneratePredictions();
  const generateInsights = useGenerateInsights();
  const buildProfile = useBuildBehaviorProfile();
  const onboarding = useOnboardingStatus();
  const { setProfile } = useBehaviorContext();

  useEffect(() => {
    if (profile.data) {
      setProfile(profile.data);
    }
  }, [profile.data, setProfile]);

  const aiInsights =
    history.data?.insights.filter((insight) => !insight.predictive) ?? [];
  const frictionGroups =
    friction.data && friction.data.friction_points.length > 0
      ? groupFriction(friction.data.friction_points)
      : [];

  return (
    <section aria-labelledby="insights-heading">
      <h1 id="insights-heading">Insights</h1>
      <AIStatusIndicator />

      <div>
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
          <p data-testid="build-result">
            Profile rebuilt from collected activity.
          </p>
        )}
      </div>

      {onboarding.data && !onboarding.data.observation_complete && (
        <p data-testid="insights-observation-note">
          Early preview — observation Day{' '}
          {(onboarding.data.observation_elapsed_days ?? 0) + 1} of{' '}
          {onboarding.data.observation_days ?? 7}. Workflows, friction, and
          insights below update as soon as data is collected; only
          prescriptive recommendations wait for the full period. Progress is
          saved across restarts.
        </p>
      )}

      {(profile.isLoading || friction.isLoading || workflows.isLoading) && (
        <p role="status">Loading insights…</p>
      )}
      {(profile.isError || friction.isError || workflows.isError) && (
        <p role="alert">
          Could not load behavior insights. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}

      <CollapsibleSection title="Behavior snapshot" sectionId="behavior-snapshot">
        {profile.data && (
          <>
            <h3>Profile summary</h3>
            <p>
              Friction score{' '}
              <strong data-testid="friction-score">
                {Math.round(profile.data.friction_score * 100)}%
              </strong>
            </p>
            <h3>Interests</h3>
            {profile.data.interests.length === 0 ? (
              <p>No interests detected yet.</p>
            ) : (
              <ul aria-label="Interests" style={{ listStyle: 'none', padding: 0 }}>
                {profile.data.interests.map((interest) => (
                  <li
                    key={interest}
                    style={{ display: 'inline', marginRight: '0.5rem' }}
                  >
                    <InterestTag
                      name={interest}
                      confidence={
                        profile.data?.interest_confidence?.[interest]
                      }
                    />
                  </li>
                ))}
              </ul>
            )}
          </>
        )}

        {workflows.data && (
          <>
            <h3>Workflows</h3>
            {workflows.data.workflows.length === 0 ? (
              <p>No workflows detected yet.</p>
            ) : (
              <p data-testid="workflow-summary">
                {workflows.data.workflows.length} workflow
                {workflows.data.workflows.length === 1 ? '' : 's'} detected — top:{' '}
                <strong>{workflows.data.workflows[0].name}</strong>
              </p>
            )}
          </>
        )}
      </CollapsibleSection>

      <CollapsibleSection title="Friction signals" sectionId="friction-signals">
        {friction.data && frictionGroups.length === 0 && (
          <p>No friction detected.</p>
        )}
        {frictionGroups.map((group) => (
          <FrictionGroup key={group.type} group={group} />
        ))}
      </CollapsibleSection>

      <div>
        <button
          type="button"
          data-testid="generate-insights"
          disabled={generateInsights.isPending}
          onClick={() => generateInsights.mutate()}
        >
          Generate insights
        </button>{' '}
        <button
          type="button"
          data-testid="generate-predictions"
          disabled={generate.isPending}
          onClick={() => generate.mutate()}
        >
          Generate predictions
        </button>
        <p data-testid="insights-duration-note">
          AI insights take a few minutes on CPU — the app waits for the
          local model. Predictions are rule-based and fast.
        </p>
        {(generateInsights.isPending || generate.isPending) && (
          <p data-testid="insights-generate-pending">
            {generateInsights.isPending
              ? 'Generating insights…'
              : 'Analyzing temporal patterns…'}
          </p>
        )}
        {generateInsights.isError && (
          <p data-testid="insights-generate-error">
            {isTimeoutError(generateInsights.error)
              ? TIMEOUT_MESSAGE
              : (apiErrorDetail(generateInsights.error) ??
                'Insight generation failed. The local AI may be disabled or a behavior profile may not exist yet.')}
          </p>
        )}
        {generate.isError && (
          <p data-testid="generate-error">Prediction generation failed.</p>
        )}
        {generateInsights.isSuccess && (
          <p data-testid="insights-generate-result">
            {generateInsights.data.generated > 0
              ? `Generated ${generateInsights.data.generated} insight${generateInsights.data.generated === 1 ? '' : 's'} — shown in AI insights below.`
              : 'No new insights — everything found is already stored.'}
          </p>
        )}
        {generate.isSuccess && (
          <p data-testid="generate-result">
            {generate.data.generated > 0
              ? `Generated ${generate.data.generated} prediction${generate.data.generated === 1 ? '' : 's'} — shown in Predictive insights below.`
              : 'No strong daily patterns found yet — check back after more regular usage.'}
          </p>
        )}
      </div>

      <CollapsibleSection title="AI insights" sectionId="ai-insights">
        {history.isLoading && (
          <p data-testid="history-loading">Loading stored insights…</p>
        )}
        {history.isError && (
          <p data-testid="history-error">
            Could not load historical insights. Is the backend running on
            127.0.0.1:8000?
          </p>
        )}
        {history.data &&
          (aiInsights.length === 0 ? (
            <p>No AI insights stored yet — run Generate insights above.</p>
          ) : (
            <ul aria-label="AI insights" style={{ listStyle: 'none', padding: 0 }}>
              {aiInsights.map((insight) => (
                <li key={insight.id}>
                  <InsightCard insight={insight} />
                </li>
              ))}
            </ul>
          ))}
      </CollapsibleSection>

      <CollapsibleSection
        title="Predictive insights"
        sectionId="predictive-insights"
      >
        {predictions.isLoading && (
          <p data-testid="predictions-loading">Loading predictions…</p>
        )}
        {predictions.isError && (
          <p data-testid="predictions-error">
            Could not load predictive insights. Is the backend running on
            127.0.0.1:8000?
          </p>
        )}
        {predictions.data &&
          (predictions.data.insights.length === 0 ? (
            <p>
              No predictions yet —{' '}
              {onboarding.data && (onboarding.data.distinct_active_days ?? 0) > 0
                ? `you have ${onboarding.data.distinct_active_days} active day${onboarding.data.distinct_active_days === 1 ? '' : 's'} of data; run Generate predictions above to create them.`
                : 'run generation once a few days of activity have been collected.'}
            </p>
          ) : (
            <ul aria-label="Predictive insights" style={{ listStyle: 'none', padding: 0 }}>
              {predictions.data.insights.map((insight) => (
                <li key={insight.id}>
                  <InsightCard insight={insight} />
                </li>
              ))}
            </ul>
          ))}
      </CollapsibleSection>

      <h2>Knowledge graph</h2>
      <KnowledgeGraphPreview />
    </section>
  );
}

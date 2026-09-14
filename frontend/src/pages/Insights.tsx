import { useEffect, useState } from 'react';
import FrictionPoint from '../components/FrictionPoint';
import InsightCard from '../components/InsightCard';
import InterestTag from '../components/InterestTag';
import KnowledgeGraphPreview from '../components/KnowledgeGraphPreview';
import { useBehaviorContext } from '../contexts/BehaviorContext';
import { useBehaviorProfile, useFrictionPoints, useWorkflows } from '../hooks/useBehavior';
import {
  useGenerateInsights,
  useGeneratePredictions,
  useInsights,
  usePredictiveInsights,
} from '../hooks/useInsights';
import { useOnboardingStatus } from '../hooks/useOnboarding';

type InsightsTab = 'historical' | 'predictive';

const TABS: ReadonlyArray<{ id: InsightsTab; label: string }> = [
  { id: 'historical', label: 'Historical insights' },
  { id: 'predictive', label: 'Predictive insights' },
];

export default function Insights() {
  const profile = useBehaviorProfile();
  const friction = useFrictionPoints();
  const workflows = useWorkflows();
  const history = useInsights();
  const predictions = usePredictiveInsights();
  const generate = useGeneratePredictions();
  const generateInsights = useGenerateInsights();
  const onboarding = useOnboardingStatus();
  const [tab, setTab] = useState<InsightsTab>('historical');
  const { setProfile } = useBehaviorContext();

  useEffect(() => {
    if (profile.data) {
      setProfile(profile.data);
    }
  }, [profile.data, setProfile]);

  return (
    <section aria-labelledby="insights-heading">
      <h1 id="insights-heading">Insights</h1>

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

      {profile.data && (
        <>
          <h2>Profile summary</h2>
          <p>
            Friction score{' '}
            <strong data-testid="friction-score">
              {Math.round(profile.data.friction_score * 100)}%
            </strong>
          </p>
          <h2>Interests</h2>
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
          <h2>Workflows</h2>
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

      {friction.data && (
        <>
          <h2>Friction points</h2>
          {friction.data.friction_points.length === 0 ? (
            <p>No friction detected.</p>
          ) : (
            <ul aria-label="Friction points">
              {friction.data.friction_points.map((point) => (
                <FrictionPoint
                  key={`${point.type}:${point.context}`}
                  point={point}
                />
              ))}
            </ul>
          )}
        </>
      )}

      <h2>Generated insights</h2>
      <div role="tablist" aria-label="Generated insight views">
        {TABS.map(({ id, label }) => (
          <button
            key={id}
            type="button"
            role="tab"
            id={`tab-${id}`}
            aria-selected={tab === id}
            aria-controls={`panel-${id}`}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'historical' ? (
        <div
          role="tabpanel"
          id="panel-historical"
          aria-labelledby="tab-historical"
          data-testid="panel-historical"
        >
          {history.isLoading && (
            <p data-testid="history-loading">Loading stored insights…</p>
          )}
          {history.isError && (
            <p data-testid="history-error">
              Could not load historical insights. Is the backend running on
              127.0.0.1:8000?
            </p>
          )}
          <button
            type="button"
            data-testid="generate-insights"
            disabled={generateInsights.isPending}
            onClick={() => generateInsights.mutate()}
          >
            Generate insights
          </button>
          {generateInsights.isPending && (
            <p data-testid="insights-generate-pending">Generating insights…</p>
          )}
          {generateInsights.isError && (
            <p data-testid="insights-generate-error">
              Insight generation failed. The local AI may be disabled or a
              behavior profile may not exist yet.
            </p>
          )}
          {generateInsights.isSuccess && (
            <p data-testid="insights-generate-result">
              Generated {generateInsights.data.generated} insight
              {generateInsights.data.generated === 1 ? '' : 's'}.
            </p>
          )}
          {history.data &&
            (history.data.insights.length === 0 ? (
              <p>No historical insights stored yet.</p>
            ) : (
              <ul aria-label="Historical insights" style={{ listStyle: 'none', padding: 0 }}>
                {history.data.insights.map((insight) => (
                  <li key={insight.id}>
                    <InsightCard insight={insight} />
                  </li>
                ))}
              </ul>
            ))}
        </div>
      ) : (
        <div
          role="tabpanel"
          id="panel-predictive"
          aria-labelledby="tab-predictive"
          data-testid="panel-predictive"
        >
          <button
            type="button"
            data-testid="generate-predictions"
            disabled={generate.isPending}
            onClick={() => generate.mutate()}
          >
            Generate predictions
          </button>
          {generate.isPending && (
            <p data-testid="generate-pending">Analyzing temporal patterns…</p>
          )}
          {generate.isError && (
            <p data-testid="generate-error">Prediction generation failed.</p>
          )}
          {generate.isSuccess && generate.data.generated > 0 && (
            <p data-testid="generate-result">
              Generated {generate.data.generated} prediction
              {generate.data.generated === 1 ? '' : 's'}.
            </p>
          )}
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
                No predictions yet — run generation once a few days of
                activity have been collected.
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
        </div>
      )}

      <h2>Knowledge graph</h2>
      <KnowledgeGraphPreview />
    </section>
  );
}

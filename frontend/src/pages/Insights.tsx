import { useEffect } from 'react';
import FrictionPoint from '../components/FrictionPoint';
import InterestTag from '../components/InterestTag';
import { useBehaviorContext } from '../contexts/BehaviorContext';
import { useBehaviorProfile, useFrictionPoints, useWorkflows } from '../hooks/useBehavior';

export default function Insights() {
  const profile = useBehaviorProfile();
  const friction = useFrictionPoints();
  const workflows = useWorkflows();
  const { setProfile } = useBehaviorContext();

  useEffect(() => {
    if (profile.data) {
      setProfile(profile.data);
    }
  }, [profile.data, setProfile]);

  return (
    <section aria-labelledby="insights-heading">
      <h1 id="insights-heading">Insights</h1>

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
    </section>
  );
}

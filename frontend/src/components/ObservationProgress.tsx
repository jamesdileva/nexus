import { useOnboardingStatus } from '../hooks/useOnboarding';
import { useSettings } from '../hooks/useSettings';

export default function ObservationProgress() {
  const status = useOnboardingStatus();
  const settings = useSettings();

  if (status.isLoading || settings.isLoading) {
    return <p role="status">Loading observation progress…</p>;
  }
  if (status.isError || settings.isError || !status.data || !settings.data) {
    return <p role="alert">Could not load observation progress.</p>;
  }

  const total = Math.max(settings.data.observation_days, 1);
  const remaining = status.data.observation_days_remaining;
  const completed = Math.min(Math.max(total - remaining, 0), total);
  const percent = Math.round((completed / total) * 100);

  return (
    <div>
      <h2>Observation period</h2>
      <p>
        Day {completed} of {total} —{' '}
        <strong data-testid="days-remaining">{remaining}</strong> days remaining
      </p>
      <div
        role="progressbar"
        aria-label="Observation period progress"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
        style={{ background: '#e2e8f0', borderRadius: 4, height: 8 }}
      >
        <div
          data-testid="progress-fill"
          style={{
            background: '#2563eb',
            borderRadius: 4,
            height: '100%',
            width: `${percent}%`,
          }}
        />
      </div>
    </div>
  );
}

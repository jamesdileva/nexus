import { useState } from 'react';
import { OBSERVATION_PERIOD_OPTIONS, type AppSettings } from '../api/settings';
import { useRestartObservation } from '../hooks/useOnboarding';
import { useUpdateSettings } from '../hooks/useSettings';

export default function ObservationSettings({
  initial,
}: {
  initial: AppSettings;
}) {
  const [selectedDays, setSelectedDays] = useState(initial.observation_days);
  const updateSettings = useUpdateSettings();
  const restart = useRestartObservation();

  async function handleSave() {
    try {
      await updateSettings.mutateAsync({ observation_days: selectedDays });
    } catch {
      // Errors are surfaced through the mutation error states below.
    }
  }

  return (
    <section aria-labelledby="observation-settings-heading">
      <h2 id="observation-settings-heading">Observation</h2>

      <fieldset>
        <legend>Observation period</legend>
        {OBSERVATION_PERIOD_OPTIONS.map((days) => (
          <label key={days} style={{ display: 'block' }}>
            <input
              type="radio"
              name="observation-days"
              value={days}
              checked={selectedDays === days}
              onChange={() => setSelectedDays(days)}
            />{' '}
            {days} days
          </label>
        ))}
      </fieldset>
      <button type="button" onClick={handleSave} disabled={updateSettings.isPending}>
        Save period
      </button>
      {updateSettings.isSuccess && (
        <p role="status">Observation period saved.</p>
      )}
      {updateSettings.isError && (
        <p role="alert">
          Could not save your settings. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}

      <h3>Restart observation</h3>
      <p>
        Starts the observation period over. Your collected data is kept.
      </p>
      <button
        type="button"
        onClick={() => restart.mutate()}
        disabled={restart.isPending}
      >
        Restart Observation
      </button>
      {restart.isSuccess && (
        <p role="status">
          Observation restarted - onboarding will run again.
        </p>
      )}
      {restart.isError && (
        <p role="alert">
          Could not restart the observation period. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}
    </section>
  );
}

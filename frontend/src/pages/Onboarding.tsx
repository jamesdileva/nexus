import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  OBSERVATION_PERIOD_OPTIONS,
  PERMISSION_OPTIONS,
  permissionLabel,
  type AppSettings,
  type PermissionKey,
} from '../api/settings';
import { useCompleteOnboarding } from '../hooks/useOnboarding';
import { useSettings, useUpdateSettings } from '../hooks/useSettings';

export default function Onboarding() {
  const settings = useSettings();

  if (settings.isLoading) {
    return (
      <section aria-labelledby="onboarding-heading">
        <h1 id="onboarding-heading">Welcome to Nexus</h1>
        <p role="status">Loading settings…</p>
      </section>
    );
  }
  if (settings.isError || !settings.data) {
    return (
      <section aria-labelledby="onboarding-heading">
        <h1 id="onboarding-heading">Welcome to Nexus</h1>
        <p role="alert">
          Could not load your settings. Is the backend running on
          127.0.0.1:8000?
        </p>
      </section>
    );
  }
  return <OnboardingForm initial={settings.data} />;
}

function OnboardingForm({ initial }: { initial: AppSettings }) {
  const navigate = useNavigate();
  const [permissions, setPermissions] = useState<Record<string, boolean>>({
    ...initial.permissions,
  });
  const [observationDays, setObservationDays] = useState(
    initial.observation_days,
  );
  const updateSettings = useUpdateSettings();
  const complete = useCompleteOnboarding();

  function togglePermission(key: PermissionKey) {
    setPermissions((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  async function handleComplete() {
    try {
      await updateSettings.mutateAsync({
        permissions,
        observation_days: observationDays,
      });
      await complete.mutateAsync();
      navigate('/');
    } catch {
      // Errors are surfaced through the mutation error states below.
    }
  }

  const saving = updateSettings.isPending || complete.isPending;

  return (
    <section aria-labelledby="onboarding-heading">
      <h1 id="onboarding-heading">Welcome to Nexus</h1>
      <p>
        Nexus observes how you work and recommends ways to improve it. All data
        stays on this device.
      </p>

      {(updateSettings.isError || complete.isError) && (
        <p role="alert">
          Could not save your settings. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}

      <fieldset>
        <legend>What may Nexus observe?</legend>
        {PERMISSION_OPTIONS.map((option) => (
          <label key={option} style={{ display: 'block' }}>
            <input
              type="checkbox"
              checked={permissions[option] === true}
              onChange={() => togglePermission(option)}
            />{' '}
            {permissionLabel(option)}
          </label>
        ))}
      </fieldset>

      <fieldset>
        <legend>Observation period</legend>
        {OBSERVATION_PERIOD_OPTIONS.map((days) => (
          <label key={days} style={{ display: 'block' }}>
            <input
              type="radio"
              name="observation-days"
              value={days}
              checked={observationDays === days}
              onChange={() => setObservationDays(days)}
            />{' '}
            {days} days
          </label>
        ))}
      </fieldset>

      <button type="button" onClick={handleComplete} disabled={saving}>
        Complete setup
      </button>
    </section>
  );
}

import { PERMISSION_OPTIONS, type PermissionKey } from '../api/settings';
import DataExporter from '../components/DataExporter';
import ObservationSettings from '../components/ObservationSettings';
import PermissionToggle from '../components/PermissionToggle';
import ThemeToggle from '../components/ThemeToggle';
import { useSettings, useUpdateSettings } from '../hooks/useSettings';

export default function Settings() {
  const settings = useSettings();
  const updateSettings = useUpdateSettings();

  if (settings.isLoading) {
    return (
      <section aria-labelledby="settings-heading">
        <h1 id="settings-heading">Settings</h1>
        <p role="status">Loading settings…</p>
      </section>
    );
  }
  if (settings.isError || !settings.data) {
    return (
      <section aria-labelledby="settings-heading">
        <h1 id="settings-heading">Settings</h1>
        <p role="alert">
          Could not load your settings. Is the backend running on
          127.0.0.1:8000?
        </p>
      </section>
    );
  }

  async function togglePermission(permission: PermissionKey) {
    if (!settings.data) {
      return;
    }
    try {
      await updateSettings.mutateAsync({
        permissions: {
          ...settings.data.permissions,
          [permission]: settings.data.permissions[permission] !== true,
        },
      });
    } catch {
      // Errors are surfaced through the mutation error states below.
    }
  }

  return (
    <section aria-labelledby="settings-heading">
      <h1 id="settings-heading">Settings</h1>
      {updateSettings.isError && (
        <p role="alert">
          Could not save your settings. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}

      <section aria-labelledby="permissions-heading">
        <h2 id="permissions-heading">Permissions</h2>
        {PERMISSION_OPTIONS.map((option) => (
          <PermissionToggle
            key={option}
            permission={option}
            checked={settings.data.permissions[option] === true}
            onToggle={togglePermission}
          />
        ))}
      </section>

      <section aria-labelledby="appearance-heading">
        <h2 id="appearance-heading">Appearance</h2>
        <ThemeToggle />
      </section>

      <ObservationSettings initial={settings.data} />
      <DataExporter />
    </section>
  );
}

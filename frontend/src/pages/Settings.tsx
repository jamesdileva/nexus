import { useState } from 'react';
import { PERMISSION_OPTIONS, type PermissionKey } from '../api/settings';
import AIStatusIndicator from '../components/AIStatusIndicator';
import DataExporter from '../components/DataExporter';
import ObservationSettings from '../components/ObservationSettings';
import PermissionToggle from '../components/PermissionToggle';
import ThemeToggle from '../components/ThemeToggle';
import { useAiStatus } from '../hooks/useAi';
import { useSettings, useUpdateSettings } from '../hooks/useSettings';

export default function Settings() {
  const settings = useSettings();
  const updateSettings = useUpdateSettings();
  const aiStatus = useAiStatus();
  const [modelDraft, setModelDraft] = useState<string | null>(null);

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

  async function toggleAiEnabled() {
    if (!settings.data) {
      return;
    }
    try {
      await updateSettings.mutateAsync({
        ai_enabled: settings.data.ai_enabled !== true,
      });
    } catch {
      // Errors are surfaced through the mutation error states below.
    }
  }

  async function saveAiModel() {
    const model = (modelDraft ?? settings.data?.ai_model ?? '').trim();
    if (!model) {
      return;
    }
    try {
      await updateSettings.mutateAsync({ ai_model: model });
      setModelDraft(null);
    } catch {
      // Errors are surfaced through the mutation error states below.
    }
  }

  const savedModel = settings.data?.ai_model ?? 'qwen2.5:7b-instruct';
  const installedModels = aiStatus.data?.models ?? [];
  const modelMissing =
    settings.data?.ai_enabled === true &&
    installedModels.length > 0 &&
    !installedModels.includes((modelDraft ?? savedModel).trim());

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

      <section aria-labelledby="ai-heading">
        <h2 id="ai-heading">Local AI</h2>
        <AIStatusIndicator />
        <label>
          <input
            type="checkbox"
            checked={settings.data.ai_enabled === true}
            onChange={() => void toggleAiEnabled()}
          />{' '}
          Enable local AI insights (Ollama on this device only)
        </label>
        <div>
          <label>
            Model{' '}
            <input
              aria-label="Ollama model"
              list="ai-model-options"
              value={modelDraft ?? savedModel}
              onChange={(event) => setModelDraft(event.target.value)}
            />
          </label>
          <datalist id="ai-model-options">
            {installedModels.map((model) => (
              <option key={model} value={model} />
            ))}
          </datalist>{' '}
          <button
            type="button"
            disabled={updateSettings.isPending}
            onClick={() => void saveAiModel()}
          >
            Save model
          </button>
        </div>
        {modelMissing && (
          <p role="note" data-testid="ai-model-warning">
            “{(modelDraft ?? savedModel).trim()}” is not installed in Ollama.
            Run `ollama pull {(modelDraft ?? savedModel).trim()}` or pick an
            installed model — insight generation will fail until then.
          </p>
        )}
      </section>

      <ObservationSettings initial={settings.data} />
      <DataExporter />
    </section>
  );
}

import { api } from './activity';

export type PermissionKey = 'applications' | 'browser' | 'files';

export const PERMISSION_OPTIONS: PermissionKey[] = [
  'applications',
  'browser',
  'files',
];

export const OBSERVATION_PERIOD_OPTIONS = [7, 14, 30];

export interface AppSettings {
  permissions: Record<string, boolean>;
  observation_days: number;
  ai_enabled: boolean;
  /** Present on current backends; optional so older fixtures stay valid. */
  ai_model?: string;
}

export interface SettingsUpdate {
  permissions?: Record<string, boolean>;
  observation_days?: number;
  ai_enabled?: boolean;
  ai_model?: string;
}

export function permissionLabel(permission: PermissionKey): string {
  return permission.charAt(0).toUpperCase() + permission.slice(1);
}

export async function fetchSettings(): Promise<AppSettings> {
  const { data } = await api.get<AppSettings>('/settings');
  return data;
}

export async function updateSettings(
  update: SettingsUpdate,
): Promise<AppSettings> {
  const { data } = await api.put<AppSettings>('/settings', update);
  return data;
}

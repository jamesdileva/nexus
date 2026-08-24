import type { ReactNode } from 'react';
import { useSettings } from '../hooks/useSettings';

interface PermissionGateProps {
  permission: string;
  children: ReactNode;
  fallback?: ReactNode;
}

export default function PermissionGate({
  permission,
  children,
  fallback = null,
}: PermissionGateProps) {
  const settings = useSettings();

  if (settings.isLoading) {
    return <>{fallback}</>;
  }
  if (!settings.data || settings.data.permissions[permission] !== true) {
    return <>{fallback}</>;
  }
  return <>{children}</>;
}

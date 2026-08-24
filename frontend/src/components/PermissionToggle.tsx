import { permissionLabel, type PermissionKey } from '../api/settings';

interface PermissionToggleProps {
  permission: PermissionKey;
  checked: boolean;
  disabled?: boolean;
  onToggle: (permission: PermissionKey) => void;
}

export default function PermissionToggle({
  permission,
  checked,
  disabled = false,
  onToggle,
}: PermissionToggleProps) {
  return (
    <label style={{ display: 'block' }}>
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={() => onToggle(permission)}
      />{' '}
      {permissionLabel(permission)}
    </label>
  );
}

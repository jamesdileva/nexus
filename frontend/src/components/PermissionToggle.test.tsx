import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import PermissionToggle from './PermissionToggle';

describe('PermissionToggle', () => {
  it('renders the permission label with its checked state', () => {
    render(
      <PermissionToggle
        permission="browser"
        checked
        onToggle={() => undefined}
      />,
    );
    const checkbox = screen.getByRole('checkbox', { name: 'Browser' });
    expect(checkbox).toBeChecked();
  });

  it('renders unchecked when permission is not granted', () => {
    render(
      <PermissionToggle
        permission="files"
        checked={false}
        onToggle={() => undefined}
      />,
    );
    expect(screen.getByRole('checkbox', { name: 'Files' })).not.toBeChecked();
  });

  it('reports toggles for its own permission key', () => {
    const onToggle = vi.fn();
    render(
      <PermissionToggle
        permission="applications"
        checked={false}
        onToggle={onToggle}
      />,
    );
    fireEvent.click(screen.getByRole('checkbox', { name: 'Applications' }));
    expect(onToggle).toHaveBeenCalledWith('applications');
  });

  it('disables the input when asked', () => {
    render(
      <div>
        <PermissionToggle
          permission="files"
          checked={false}
          disabled
          onToggle={() => undefined}
        />
      </div>,
    );
    expect(screen.getByRole('checkbox')).toBeDisabled();
  });
});

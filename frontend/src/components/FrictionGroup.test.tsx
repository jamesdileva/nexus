import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { FrictionSignal } from '../api/behavior';
import FrictionGroup, {
  formatFrictionType,
  groupFriction,
} from './FrictionGroup';

const signals: FrictionSignal[] = [
  {
    type: 'excessive_switching',
    severity: 'medium',
    count: 14,
    context: '14 app switches during 2026-08-20 09:00',
    threshold: 10,
  },
  {
    type: 'excessive_switching',
    severity: 'high',
    count: 53,
    context: '53 app switches during 2026-09-14 04:00',
    threshold: 10,
  },
  {
    type: 'repeated_actions',
    severity: 'low',
    count: 6,
    context: "'a' -> 'b' repeated 6 times",
    threshold: 5,
  },
];

describe('groupFriction', () => {
  it('collapses signals by type with worst severity first', () => {
    const groups = groupFriction(signals);
    expect(groups.map((group) => group.type)).toEqual([
      'excessive_switching',
      'repeated_actions',
    ]);
    const switching = groups[0];
    expect(switching.points.map((point) => point.count)).toEqual([53, 14]);
    expect(switching.topSeverity).toBe('high');
    expect(switching.totalCount).toBe(67);
  });

  it('humanizes type names', () => {
    expect(formatFrictionType('excessive_switching')).toBe(
      'Excessive switching',
    );
  });
});

describe('FrictionGroup', () => {
  it('renders a count header and expands to the signals', () => {
    const [group] = groupFriction(signals);
    render(<FrictionGroup group={group} />);
    const toggle = screen.getByTestId(
      'section-toggle-friction-excessive_switching',
    );
    expect(toggle).toHaveTextContent(/Excessive switching ×2 · high/);
    expect(
      screen.queryByText(/53 app switches during/),
    ).not.toBeInTheDocument();
    fireEvent.click(toggle);
    expect(
      screen.getByText(/53 app switches during/),
    ).toBeInTheDocument();
  });
});

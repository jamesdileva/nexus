import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { FrictionSignal } from '../api/behavior';
import FrictionDashboard, {
  scoreSeverity,
  topFrictionPoints,
} from './FrictionDashboard';

const switching: FrictionSignal = {
  type: 'excessive_switching',
  severity: 'high',
  count: 24,
  context: '24 app switches during 2026-08-20 14:00',
  threshold: 10,
  recommendation_hint:
    'Batch similar tasks into dedicated blocks (opportunity template: Context Switch Minimizer)',
};

const repeated: FrictionSignal = {
  type: 'repeated_actions',
  severity: 'medium',
  count: 8,
  context: "'Slack' -> 'Gmail' repeated 8 times on 2026-08-20",
  threshold: 5,
  recommendation_hint:
    'Automate this repeated app sequence (opportunity template: Daily Startup Automator)',
};

describe('scoreSeverity', () => {
  it.each([
    [0.0, 'low'],
    [0.29, 'low'],
    [0.3, 'medium'],
    [0.59, 'medium'],
    [0.6, 'high'],
    [1.0, 'high'],
  ])('maps %f to %s', (score, expected) => {
    expect(scoreSeverity(score)).toBe(expected);
  });
});

describe('topFrictionPoints', () => {
  it('orders by severity then count and respects the limit', () => {
    const low: FrictionSignal = { ...repeated, severity: 'low', count: 9 };
    const ranked = topFrictionPoints([repeated, low, switching], 2);
    expect(ranked).toEqual([switching, repeated]);
  });
});

describe('FrictionDashboard', () => {
  it('color-codes a high score', () => {
    render(<FrictionDashboard score={0.7} points={[switching]} />);
    const value = screen.getByTestId('friction-score-value');
    expect(value).toHaveAttribute('data-score-severity', 'high');
    expect(value).toHaveStyle({ color: '#dc2626' });
    expect(value).toHaveTextContent('70%');
  });

  it('shows green for a low score', () => {
    render(<FrictionDashboard score={0.1} points={[]} />);
    expect(screen.getByTestId('friction-score-value')).toHaveAttribute(
      'data-score-severity',
      'low',
    );
  });

  it('lists friction points ordered by severity with hints', () => {
    render(<FrictionDashboard score={0.4} points={[repeated, switching]} />);
    expect(screen.getByRole('list', { name: 'Top friction points' }))
      .toHaveTextContent(/excessive switching.*repeated actions/s);
    expect(screen.getAllByTestId('friction-hint')).toHaveLength(2);
  });

  it('renders an empty state without signals', () => {
    render(<FrictionDashboard score={0} points={[]} />);
    expect(screen.getByText('No friction detected.')).toBeInTheDocument();
    expect(
      screen.queryByRole('list', { name: 'Top friction points' }),
    ).not.toBeInTheDocument();
  });
});

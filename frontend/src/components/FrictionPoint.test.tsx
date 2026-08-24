import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { FrictionSignal } from '../api/behavior';
import FrictionPoint from './FrictionPoint';

const signal: FrictionSignal = {
  type: 'excessive_switching',
  severity: 'high',
  count: 14,
  context: '14 switches/hour between apps',
  threshold: 10,
};

describe('FrictionPoint', () => {
  it('renders severity badge with matching data attribute', () => {
    render(<FrictionPoint point={signal} />);
    const badge = screen.getByText('high');
    expect(badge).toHaveAttribute('data-severity', 'high');
  });

  it('renders type, count vs threshold, and context', () => {
    render(<FrictionPoint point={signal} />);
    expect(screen.getByTestId('friction-excessive_switching')).toBeInTheDocument();
    expect(screen.getByText('excessive switching')).toBeInTheDocument();
    expect(screen.getByText(/observed 14x \(threshold 10\)/)).toBeInTheDocument();
    expect(screen.getByText(signal.context)).toBeInTheDocument();
  });

  it('maps medium severity to its badge style', () => {
    render(
      <FrictionPoint point={{ ...signal, severity: 'medium' }} />,
    );
    expect(screen.getByText('medium')).toHaveAttribute('data-severity', 'medium');
  });
});

import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { FrictionSignal } from '../api/behavior';
import FrictionHeatmap, { switchingByHour } from './FrictionHeatmap';

// Context must mirror the backend format from
// backend/app/services/analysis/friction_detector.py ('<n> app switches
// during <YYYY-MM-DD> <HH>:00'); SWITCHING_CONTEXT_RE silently skips
// anything else (contract-locked by backend TestHeatmapContextContract).
function switching(context: string, count = 14): FrictionSignal {
  return {
    type: 'excessive_switching',
    severity: 'high',
    count,
    context,
    threshold: 10,
  };
}

describe('switchingByHour', () => {
  it('extracts day/hour buckets only from excessive_switching signals', () => {
    const other: FrictionSignal = {
      type: 'manual_process',
      severity: 'medium',
      count: 3,
      context: 'Apps opened before noon on 2026-08-20 09:00',
      threshold: 3,
    };
    const result = switchingByHour([
      switching('24 app switches during 2026-08-20 14:00', 24),
      switching('11 app switches during 2026-08-21 09:00'),
      other,
    ]);
    expect([...result.keys()]).toEqual(['2026-08-20', '2026-08-21']);
    expect(result.get('2026-08-20')?.get(14)).toBe(24);
    expect(result.get('2026-08-21')?.get(9)).toBe(14);
    expect(result.get('2026-08-20')?.get(9)).toBeUndefined();
  });

  it('keeps the highest count when one hour repeats', () => {
    const result = switchingByHour([
      switching('12 app switches during 2026-08-20 10:00', 12),
      switching('18 app switches during 2026-08-20 10:00', 18),
    ]);
    expect(result.get('2026-08-20')?.get(10)).toBe(18);
  });

  it('ignores unparsable contexts', () => {
    expect(switchingByHour([switching('many switches recently')]).size).toBe(0);
  });
});

describe('FrictionHeatmap', () => {
  it('shows an empty state without switching data', () => {
    render(<FrictionHeatmap points={[]} />);
    expect(
      screen.getByText('No switching intensity recorded yet.'),
    ).toBeInTheDocument();
  });

  it('renders one row of 24 cells per day with intensity colors', () => {
    render(
      <FrictionHeatmap
        points={[switching('24 app switches during 2026-08-20 14:00', 24)]}
      />,
    );
    const heatmap = screen.getByTestId('friction-heatmap');
    expect(heatmap).toHaveAttribute(
      'aria-label',
      'Hourly app switching intensity heatmap',
    );
    const cells = heatmap.querySelectorAll('span[title]');
    expect(cells).toHaveLength(1);
    expect(cells[0]).toHaveAttribute(
      'title',
      '2026-08-20 14:00 — 24 switches',
    );
    expect(cells[0]).toHaveStyle({ backgroundColor: '#dc2626' });
    expect(heatmap.textContent).toContain('2026-08-20');
  });

  it('colors medium intensity hours amber', () => {
    render(
      <FrictionHeatmap
        points={[switching('12 app switches during 2026-08-20 10:00', 12)]}
      />,
    );
    const cell = screen.getByTestId('friction-heatmap').querySelector('span[title]');
    expect(cell).toHaveStyle({ backgroundColor: '#f59e0b' });
  });
});

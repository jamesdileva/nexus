import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import AppBreakdown from './AppBreakdown';
import type { AppBreakdownEntry } from '../api/activity';

const entries: AppBreakdownEntry[] = [
  { application: 'chrome.exe', category: null, total_ms: 1_800_000, percentage: 30 },
  { application: 'Code.exe', category: 'Development', total_ms: 4_200_000, percentage: 70 },
];

describe('AppBreakdown', () => {
  it('renders one row per application with category, time and share', () => {
    render(<AppBreakdown data={entries} />);
    const rows = screen.getAllByRole('row');
    expect(rows).toHaveLength(entries.length + 1);
    expect(screen.getByText('Code.exe')).toBeInTheDocument();
    expect(screen.getByText('Development')).toBeInTheDocument();
    expect(screen.getByText('Uncategorized')).toBeInTheDocument();
    expect(screen.getByText('70.0%')).toBeInTheDocument();
    expect(screen.getByText('1h 10m')).toBeInTheDocument();
  });

  it('sorts rows by descending time', () => {
    const { container } = render(<AppBreakdown data={entries} />);
    const firstDataCell = container.querySelectorAll('tbody tr td')[0];
    expect(firstDataCell).toHaveTextContent('Code.exe');
  });

  it('shows an empty state when there is no data', () => {
    render(<AppBreakdown data={[]} />);
    expect(screen.getByText(/no applications recorded/i)).toBeInTheDocument();
  });
});

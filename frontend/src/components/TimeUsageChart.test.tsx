import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import TimeUsageChart from './TimeUsageChart';
import type { AppBreakdownEntry } from '../api/activity';

const entries: AppBreakdownEntry[] = [
  { application: 'chrome.exe', category: null, total_ms: 600_000, percentage: 33.3 },
  { application: 'Code.exe', category: 'Development', total_ms: 1_200_000, percentage: 66.7 },
];

describe('TimeUsageChart', () => {
  it('renders one bar row per application', () => {
    render(<TimeUsageChart data={entries} />);
    expect(screen.getByTestId('chart-row-Code.exe')).toBeInTheDocument();
    expect(screen.getByTestId('chart-row-chrome.exe')).toBeInTheDocument();
  });

  it('orders rows by descending time', () => {
    render(<TimeUsageChart data={entries} />);
    const first = screen.getByText('Code.exe');
    const second = screen.getByText('chrome.exe');
    expect(
      first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it('shows percentages only when enabled', () => {
    const { unmount } = render(<TimeUsageChart data={entries} />);
    expect(screen.queryByText(/66\.7%/)).not.toBeInTheDocument();
    expect(screen.getByText('20m')).toBeInTheDocument();

    unmount();
    render(<TimeUsageChart data={entries} showPercentages />);
    expect(screen.getByText(/66\.7%/)).toBeInTheDocument();
  });

  it('shows an empty state when there is no data', () => {
    render(<TimeUsageChart data={[]} />);
    expect(screen.getByText(/no activity recorded/i)).toBeInTheDocument();
  });

  it('color-codes bars with a rotating palette', () => {
    render(<TimeUsageChart data={entries} />);
    const codeBar = screen.getByTestId(
      'chart-bar-Code.exe',
    ) as HTMLElement | null;
    const chromeBar = screen.getByTestId(
      'chart-bar-chrome.exe',
    ) as HTMLElement | null;
    expect(codeBar?.style.background).toBeTruthy();
    expect(codeBar?.style.background).not.toBe(chromeBar?.style.background);
  });
});

import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import DailyReportCard from './DailyReportCard';
import type { DailyReport } from '../api/reports';

const fullReport: DailyReport = {
  date: '2024-01-15',
  total_duration_ms: 2 * 3_600_000 + 5 * 60_000,
  top_apps: [
    { app: 'Code.exe', duration_ms: 2 * 3_600_000 },
    { app: 'Chrome.exe', duration_ms: 5 * 60_000 },
  ],
  session_count: 3,
  peak_hours: [
    { hour: 9, duration_ms: 3_600_000 },
    { hour: 14, duration_ms: 600_000 },
  ],
  app_switches: 12,
};

describe('DailyReportCard', () => {
  it('renders totals, sessions, switches, peak hours and top apps', () => {
    render(<DailyReportCard report={fullReport} />);

    expect(
      screen.getByRole('article', { name: 'Daily report for 2024-01-15' }),
    ).toBeInTheDocument();
    expect(screen.getByText('2h 5m')).toBeInTheDocument();
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(screen.getByText('09:00, 14:00')).toBeInTheDocument();
    expect(screen.getByText('Code.exe - 2h')).toBeInTheDocument();
    expect(screen.getByText('Chrome.exe - 5m')).toBeInTheDocument();
  });

  it('shows placeholders for an empty report', () => {
    render(
      <DailyReportCard
        report={{
          date: '2024-01-16',
          total_duration_ms: 0,
          top_apps: [],
          session_count: 0,
          peak_hours: [],
          app_switches: 0,
        }}
      />,
    );

    expect(screen.getByText('No applications recorded.')).toBeInTheDocument();
    expect(screen.getByText('None recorded')).toBeInTheDocument();
  });
});

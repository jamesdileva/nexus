import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import BrowserReportCard from './BrowserReportCard';
import type { BrowserWeeklySection } from '../api/reports';

const fullSection: BrowserWeeklySection = {
  total_browsing_ms: 90 * 60_000,
  visit_count: 42,
  bookmark_count: 7,
  top_domains: [
    { domain: 'github.com', visits: 20, duration_ms: 3_600_000 },
    { domain: 'news.com', visits: 12, duration_ms: 600_000 },
  ],
  search_categories: [
    { category: 'development', count: 5 },
    { category: 'travel', count: 2 },
  ],
  daily_totals: [
    { date: '2024-01-08', duration_ms: 1_800_000 },
    { date: '2024-01-09', duration_ms: 0 },
  ],
};

describe('BrowserReportCard', () => {
  it('renders browsing time, visits, bookmarks, domains and categories', () => {
    render(<BrowserReportCard browser={fullSection} />);

    expect(
      screen.getByRole('article', { name: 'Browser report' }),
    ).toBeInTheDocument();
    expect(screen.getByText('1h 30m')).toBeInTheDocument();
    expect(screen.getByText('42')).toBeInTheDocument();
    expect(screen.getByText('7')).toBeInTheDocument();
    expect(
      screen.getByText('github.com - 20 visits - 1h'),
    ).toBeInTheDocument();
    expect(
      screen.getByText('news.com - 12 visits - 10m'),
    ).toBeInTheDocument();
    expect(screen.getByText('development (5)')).toBeInTheDocument();
    expect(screen.getByText('travel (2)')).toBeInTheDocument();
  });

  it('uses singular visit label for one visit', () => {
    render(
      <BrowserReportCard
        browser={{
          ...fullSection,
          visit_count: 1,
          top_domains: [{ domain: 'solo.io', visits: 1, duration_ms: 500 }],
          search_categories: [],
        }}
      />,
    );

    expect(screen.getByText('solo.io - 1 visit - <1m')).toBeInTheDocument();
  });

  it('shows an empty state when nothing was browsed', () => {
    render(
      <BrowserReportCard
        browser={{
          total_browsing_ms: 0,
          visit_count: 0,
          bookmark_count: 0,
          top_domains: [],
          search_categories: [],
        }}
      />,
    );

    expect(
      screen.getByText('No browsing recorded for this period.'),
    ).toBeInTheDocument();
    expect(screen.queryByRole('list')).not.toBeInTheDocument();
  });
});

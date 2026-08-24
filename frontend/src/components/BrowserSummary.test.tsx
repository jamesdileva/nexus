import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { TopDomainEntry } from '../api/browser';
import BrowserSummary from './BrowserSummary';

const domains: TopDomainEntry[] = [
  { domain: 'github.com', visit_count: 30, avg_duration_ms: 60_000 },
  { domain: 'news.ycombinator.com', visit_count: 10, avg_duration_ms: 20_000 },
];

describe('BrowserSummary', () => {
  it('shows the top domain and the total visit count', () => {
    render(<BrowserSummary domains={domains} />);
    expect(screen.getByTestId('dashboard-top-domain')).toHaveTextContent(
      'github.com',
    );
    expect(screen.getByText('40')).toBeInTheDocument();
  });

  it('renders a color-coded bar row per domain with its visit count', () => {
    render(<BrowserSummary domains={domains} />);
    expect(screen.getByTestId('browser-domain-github.com')).toBeInTheDocument();
    expect(
      screen.getByTestId('browser-domain-news.ycombinator.com'),
    ).toBeInTheDocument();
    expect(screen.getByText('30 visits')).toBeInTheDocument();
    expect(screen.getByText('10 visits')).toBeInTheDocument();

    const first = screen
      .getByTestId('browser-domain-github.com')
      .querySelector('[role="presentation"]') as HTMLElement | null;
    const second = screen
      .getByTestId('browser-domain-news.ycombinator.com')
      .querySelector('[role="presentation"]') as HTMLElement | null;
    expect(first?.style.background).toBeTruthy();
    expect(first?.style.background).not.toBe(second?.style.background);
  });

  it('scales bars relative to the busiest domain', () => {
    render(<BrowserSummary domains={domains} />);
    const bar = screen
      .getByTestId('browser-domain-news.ycombinator.com')
      .querySelector<HTMLElement>('[role="presentation"]');
    expect(bar).not.toBeNull();
    expect(parseFloat(bar?.style.width ?? '')).toBeCloseTo((10 / 30) * 100, 5);
  });

  it('shows an empty state before any browser activity exists', () => {
    render(<BrowserSummary domains={[]} />);
    expect(screen.getByText('No browser activity recorded yet.')).toBeInTheDocument();
  });
});

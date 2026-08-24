import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import DomainBreakdown from './DomainBreakdown';
import type { TopDomainEntry } from '../api/browser';

const domains: TopDomainEntry[] = [
  { domain: 'news.ycombinator.com', visit_count: 8, avg_duration_ms: 30_000 },
  { domain: 'github.com', visit_count: 24, avg_duration_ms: 90_000 },
  { domain: 'mail.google.com', visit_count: 16, avg_duration_ms: 45_000 },
];

describe('DomainBreakdown', () => {
  it('renders one bar per domain with visit counts', () => {
    render(<DomainBreakdown domains={domains} />);
    expect(screen.getByRole('list', { name: 'Top domains' })).toBeInTheDocument();
    expect(screen.getByTestId('domain-github.com')).toBeInTheDocument();
    expect(screen.getByTestId('domain-mail.google.com')).toBeInTheDocument();
    expect(screen.getByText('24')).toBeInTheDocument();
  });

  it('scales bar widths relative to the most-visited domain and sorts descending', () => {
    const { container } = render(<DomainBreakdown domains={domains} />);
    const items = container.querySelectorAll('li');
    expect(items[0]).toHaveAttribute('data-testid', 'domain-github.com');
    expect(screen.getByTestId('domain-bar-github.com').style.width).toBe('100%');
    expect(screen.getByTestId('domain-bar-news.ycombinator.com').style.width).toBe(
      '33%',
    );
  });

  it('shows an empty state when there is no data', () => {
    render(<DomainBreakdown domains={[]} />);
    expect(screen.getByText(/no browsing recorded/i)).toBeInTheDocument();
  });
});

import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import SearchCategoryChart from './SearchCategoryChart';
import type { SearchCategoryCount } from '../api/browser';

const categories: SearchCategoryCount[] = [
  { category: 'Development', count: 12 },
  { category: 'News', count: 6 },
];

describe('SearchCategoryChart', () => {
  it('renders a pie chart with a legend entry per category', () => {
    render(<SearchCategoryChart categories={categories} />);
    expect(screen.getByTestId('search-category-chart')).toBeInTheDocument();
    const legend = screen.getByRole('list', { name: 'Search categories' });
    expect(legend).toHaveTextContent('Development — 12 (67%)');
    expect(legend).toHaveTextContent('News — 6 (33%)');
  });

  it('builds the pie from conic-gradient segments covering the full circle', () => {
    render(<SearchCategoryChart categories={categories} />);
    const pie = screen.getByTestId('search-category-chart')
      .firstElementChild as HTMLElement;
    expect(pie.style.background).toContain('conic-gradient');
    expect(pie.style.background).toMatch(/360(\.0)?deg/);
  });

  it('shows an empty state when there is no data', () => {
    render(<SearchCategoryChart categories={[]} />);
    expect(screen.getByText(/no search activity recorded/i)).toBeInTheDocument();
  });
});

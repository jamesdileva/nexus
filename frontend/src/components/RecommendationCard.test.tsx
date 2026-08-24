import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { RecommendationData } from '../api/recommendations';
import RecommendationCard from './RecommendationCard';

const rec: RecommendationData = {
  id: 'rec-1',
  title: 'Batch your morning checks',
  description: 'You switch apps 24 times before 10am.',
  category: 'automation',
  evidence: ['excessive_switching: mornings', 'context_switching: IDE'],
  confidence: 0.9,
  potential_benefit: '~3 hours/month saved',
  status: 'new',
  dismissed_reason: null,
  created_at: '2026-08-24T08:00:00Z',
  updated_at: '2026-08-24T08:00:00Z',
};

describe('RecommendationCard', () => {
  it('renders title, description, category and evidence summary', () => {
    render(<RecommendationCard recommendation={rec} />);
    expect(screen.getByTestId('recommendation-rec-1')).toBeInTheDocument();
    expect(screen.getByText('Batch your morning checks')).toBeInTheDocument();
    expect(
      screen.getByText('You switch apps 24 times before 10am.'),
    ).toBeInTheDocument();
    expect(screen.getByTestId('category-rec-1')).toHaveTextContent('automation');
    expect(screen.getByTestId('evidence-summary-rec-1')).toBeInTheDocument();
    expect(screen.getByText('excessive_switching: mornings')).toBeInTheDocument();
  });

  it('colors the confidence badge by level', () => {
    render(<RecommendationCard recommendation={rec} />);
    const badge = screen.getByText('90%');
    expect(badge).toHaveAttribute('data-confidence', 'high');
    expect(badge.style.backgroundColor).toBe('rgb(5, 150, 105)');
  });

  it('maps medium and low confidence levels', () => {
    const { rerender } = render(
      <RecommendationCard recommendation={{ ...rec, confidence: 0.6 }} />,
    );
    expect(screen.getByText('60%')).toHaveAttribute('data-confidence', 'medium');

    rerender(<RecommendationCard recommendation={{ ...rec, confidence: 0.3 }} />);
    expect(screen.getByText('30%')).toHaveAttribute('data-confidence', 'low');
    expect(screen.getByText('30%').style.backgroundColor).toBe(
      'rgb(220, 38, 38)',
    );
  });

  it('truncates long evidence lists with a detail-view pointer', () => {
    render(
      <RecommendationCard
        recommendation={{
          ...rec,
          evidence: ['a', 'b', 'c', 'd', 'e'],
        }}
      />,
    );
    expect(screen.getByText('+2 more in detail view')).toBeInTheDocument();
    expect(screen.queryByText('d')).not.toBeInTheDocument();
  });

  it('omits the evidence block when empty', () => {
    render(<RecommendationCard recommendation={{ ...rec, evidence: [] }} />);
    expect(
      screen.queryByTestId('evidence-summary-rec-1'),
    ).not.toBeInTheDocument();
  });

  it('invokes onOpen from the title button when provided', () => {
    const onOpen = vi.fn();
    render(<RecommendationCard recommendation={rec} onOpen={onOpen} />);
    fireEvent.click(screen.getByRole('button', { name: rec.title }));
    expect(onOpen).toHaveBeenCalledWith('rec-1');
  });

  it('renders a plain title without an open handler', () => {
    render(<RecommendationCard recommendation={rec} />);
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });
});

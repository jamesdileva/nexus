import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { RecommendationData } from '../api/recommendations';
import RecommendationDetail from './RecommendationDetail';

vi.mock('../hooks/useRecommendations', () => ({
  useSubmitFeedback: vi.fn(),
}));

import { useSubmitFeedback } from '../hooks/useRecommendations';

const mockSubmit = vi.mocked(useSubmitFeedback);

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

function mutateMock(overrides: Record<string, unknown> = {}) {
  const mutate = vi.fn();
  return { mutate, ...overrides } as unknown as ReturnType<
    typeof useSubmitFeedback
  >;
}

beforeEach(() => {
  mockSubmit.mockReturnValue(mutateMock({ isPending: false }));
});

describe('RecommendationDetail', () => {
  it('renders the full recommendation with complete evidence', () => {
    render(<RecommendationDetail recommendation={rec} />);
    expect(
      screen.getByTestId('recommendation-detail-rec-1'),
    ).toBeInTheDocument();
    expect(screen.getByText('~3 hours/month saved')).toBeInTheDocument();
    expect(screen.getByTestId('detail-evidence')).toBeInTheDocument();
    expect(
      screen.getByText('excessive_switching: mornings'),
    ).toBeInTheDocument();
    expect(screen.getByText('context_switching: IDE')).toBeInTheDocument();
    expect(screen.getByText(/similar tools/i)).toBeInTheDocument();
    expect(screen.getByText(/coming soon/i)).toBeInTheDocument();
  });

  it('shows the empty-evidence note when none exists', () => {
    render(<RecommendationDetail recommendation={{ ...rec, evidence: [] }} />);
    expect(screen.queryByTestId('detail-evidence')).not.toBeInTheDocument();
    expect(
      screen.getByText('No evidence recorded for this recommendation.'),
    ).toBeInTheDocument();
  });

  it('submits feedback through the hook with an optional comment', () => {
    const mutate = vi.fn();
    mockSubmit.mockReturnValue(mutateMock({ mutate }));
    render(<RecommendationDetail recommendation={rec} />);
    fireEvent.change(screen.getByLabelText(/comment/i), {
      target: { value: 'helpful' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Useful' }));
    expect(mutate).toHaveBeenCalledWith({
      id: 'rec-1',
      rating: 'useful',
      comment: 'helpful',
    });
  });

  it('confirms a recorded submission on success', () => {
    const mutate = vi.fn();
    mockSubmit.mockReturnValue(
      mutateMock({ mutate, isSuccess: true, isError: false }),
    );
    render(<RecommendationDetail recommendation={rec} />);
    fireEvent.click(screen.getByRole('button', { name: 'Useful' }));
    expect(
      screen.getByText(/feedback "useful" recorded and status updated/i),
    ).toBeInTheDocument();
  });

  it('surfaces a submission failure', () => {
    mockSubmit.mockReturnValue(mutateMock({ isError: true }));
    render(<RecommendationDetail recommendation={rec} />);
    expect(
      screen.getByText(/could not submit feedback/i),
    ).toBeInTheDocument();
  });

  it('returns to the list via the close handler', () => {
    const onClose = vi.fn();
    render(<RecommendationDetail recommendation={rec} onClose={onClose} />);
    fireEvent.click(screen.getByRole('button', { name: /back to list/i }));
    expect(onClose).toHaveBeenCalledOnce();
  });
});

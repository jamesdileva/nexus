import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { FeedbackEntryData } from '../api/recommendations';
import { useFeedbackHistory } from '../hooks/useRecommendations';
import FeedbackHistory from './FeedbackHistory';

vi.mock('../hooks/useRecommendations', () => ({
  useFeedbackHistory: vi.fn(),
}));

const mockHistory = vi.mocked(useFeedbackHistory);

function makeEntry(overrides: Partial<FeedbackEntryData>): FeedbackEntryData {
  return {
    id: 'fb-1',
    recommendation_id: 'rec-1',
    recommendation_title: 'Batch your morning checks',
    category: 'automation',
    rating: 'useful',
    comment: null,
    created_at: '2026-08-24T08:00:00Z',
    ...overrides,
  };
}

describe('FeedbackHistory', () => {
  beforeEach(() => {
    mockHistory.mockReset();
  });

  it('shows a loading state while fetching', () => {
    mockHistory.mockReturnValue({
      data: undefined,
      isLoading: true,
      isError: false,
    } as never);
    render(<FeedbackHistory />);
    expect(screen.getByRole('status')).toHaveTextContent(/loading/i);
  });

  it('shows an error state when the backend is unreachable', () => {
    mockHistory.mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: true,
    } as never);
    render(<FeedbackHistory />);
    expect(screen.getByRole('alert')).toHaveTextContent(/could not load/i);
  });

  it('shows an empty state before any rating exists', () => {
    mockHistory.mockReturnValue({
      data: { entries: [] },
      isLoading: false,
      isError: false,
    } as never);
    render(<FeedbackHistory />);
    expect(screen.getByText(/no feedback recorded yet/i)).toBeInTheDocument();
  });

  it('renders entries with title, category and rating', () => {
    mockHistory.mockReturnValue({
      data: {
        entries: [
          makeEntry({}),
          makeEntry({
            id: 'fb-2',
            recommendation_id: 'rec-2',
            recommendation_title: 'Tidy your download flow',
            category: 'workflow_improvement',
            rating: 'not_useful',
          }),
        ],
      },
      isLoading: false,
      isError: false,
    } as never);
    render(<FeedbackHistory />);

    expect(screen.getByTestId('feedback-fb-1')).toHaveTextContent(
      'Batch your morning checks',
    );
    expect(screen.getByTestId('feedback-fb-1')).toHaveTextContent(
      '(automation)',
    );
    expect(screen.getByTestId('rating-fb-1')).toHaveTextContent('Useful');
    expect(screen.getByTestId('rating-fb-2')).toHaveTextContent('Not useful');
    expect(screen.getByRole('list', { name: 'Feedback entries' })).toBeInTheDocument();
    expect(screen.getByTestId('feedback-count')).toHaveTextContent(
      '2 ratings recorded',
    );
  });

  it('shows the comment only when one was given', () => {
    mockHistory.mockReturnValue({
      data: {
        entries: [makeEntry({ comment: 'Too manual for my flow.' })],
      },
      isLoading: false,
      isError: false,
    } as never);
    render(<FeedbackHistory />);
    expect(screen.getByText(/too manual for my flow/i)).toBeInTheDocument();
  });
});

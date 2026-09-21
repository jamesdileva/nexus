import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { RecommendationData } from '../api/recommendations';
import { RecommendationProvider } from '../contexts/RecommendationContext';
import {
  useGenerateRecommendations,
  useRecommendation,
  useRecommendations,
  useSubmitFeedback,
} from '../hooks/useRecommendations';
import { useOnboardingStatus } from '../hooks/useOnboarding';
import { useBuildBehaviorProfile } from '../hooks/useBehavior';
import Recommendations from './Recommendations';

vi.mock('../hooks/useRecommendations', () => ({
  useRecommendations: vi.fn(),
  useRecommendation: vi.fn(),
  useUpdateRecommendationStatus: vi.fn(),
  useSubmitFeedback: vi.fn(),
  useGenerateRecommendations: vi.fn(),
}));

vi.mock('../hooks/useOnboarding', () => ({
  useOnboardingStatus: vi.fn(),
  useCompleteOnboarding: vi.fn(),
  useRestartObservation: vi.fn(),
}));

vi.mock('../hooks/useBehavior', () => ({
  useBuildBehaviorProfile: vi.fn(),
}));

const mockList = vi.mocked(useRecommendations);
const mockDetail = vi.mocked(useRecommendation);
const mockSubmit = vi.mocked(useSubmitFeedback);
const mockGenerate = vi.mocked(useGenerateRecommendations);
const mockOnboarding = vi.mocked(useOnboardingStatus);
const mockBuildProfile = vi.mocked(useBuildBehaviorProfile);

const recA: RecommendationData = {
  id: 'rec-a',
  title: 'Batch your morning checks',
  description: 'Too many switches.',
  category: 'automation',
  evidence: ['switching: mornings'],
  confidence: 0.9,
  potential_benefit: '3h/month',
  status: 'new',
  dismissed_reason: null,
  created_at: '2026-08-24T08:00:00Z',
  updated_at: '2026-08-24T08:00:00Z',
};

const recB: RecommendationData = {
  ...recA,
  id: 'rec-b',
  title: 'Tidy your download flow',
  category: 'workflow_improvement',
  confidence: 0.4,
};

function listResult(
  recommendations: RecommendationData[],
  totalNew = recommendations.length,
) {
  return { data: { recommendations, total_new: totalNew }, isLoading: false, isError: false };
}

function renderPage() {
  return render(
    <RecommendationProvider>
      <Recommendations />
    </RecommendationProvider>,
  );
}

beforeEach(() => {
  mockList.mockReset();
  mockDetail.mockReset();
  mockSubmit.mockReset();
  mockGenerate.mockReset();
  mockOnboarding.mockReset();
  mockBuildProfile.mockReset();
  mockDetail.mockReturnValue({
    data: undefined,
    isLoading: false,
    isError: false,
  } as never);
  mockSubmit.mockReturnValue({
    mutate: vi.fn(),
    isPending: false,
    isSuccess: false,
    isError: false,
  } as never);
  mockGenerate.mockReturnValue({
    mutate: vi.fn(),
    isPending: false,
    isSuccess: false,
    isError: false,
    data: undefined,
  } as never);
  mockOnboarding.mockReturnValue({
    data: {
      onboarding_complete: true,
      observation_days_remaining: 0,
      observation_complete: true,
    },
    isLoading: false,
    isError: false,
  } as never);
  mockBuildProfile.mockReturnValue({
    mutate: vi.fn(),
    isPending: false,
    isSuccess: false,
    isError: false,
    data: undefined,
  } as never);
});

describe('Recommendations page', () => {
  it('shows a loading state while fetching', () => {
    mockList.mockReturnValue({
      data: undefined,
      isLoading: true,
      isError: false,
    } as never);
    renderPage();
    expect(screen.getByRole('status')).toHaveTextContent(/loading/i);
  });

  it('shows an error state when the backend is unreachable', () => {
    mockList.mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: true,
    } as never);
    renderPage();
    expect(screen.getByRole('alert')).toHaveTextContent(/could not load/i);
  });

  it('shows an empty state before any recommendation exists', () => {
    mockList.mockReturnValue(listResult([]) as never);
    renderPage();
    expect(screen.getByText(/no recommendations yet/i)).toBeInTheDocument();
  });

  it('renders cards with a new-count summary', () => {
    mockList.mockReturnValue(listResult([recA, recB]) as never);
    renderPage();
    expect(screen.getByTestId('recommendation-rec-a')).toBeInTheDocument();
    expect(screen.getByTestId('recommendation-rec-b')).toBeInTheDocument();
    expect(screen.getByTestId('total-new')).toHaveTextContent('2 new');
  });

  it('re-queries the backend when the status filter changes', () => {
    mockList.mockReturnValue(listResult([recA]) as never);
    renderPage();
    fireEvent.change(screen.getByLabelText('Filter by status'), {
      target: { value: 'dismissed' },
    });
    expect(mockList).toHaveBeenLastCalledWith('dismissed');
    fireEvent.change(screen.getByLabelText('Filter by status'), {
      target: { value: 'all' },
    });
    expect(mockList).toHaveBeenLastCalledWith(undefined);
  });

  it('filters client-side by category', () => {
    mockList.mockReturnValue(listResult([recA, recB]) as never);
    renderPage();
    expect(screen.getByTestId('recommendation-rec-b')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Filter by category'), {
      target: { value: 'automation' },
    });
    expect(screen.queryByTestId('recommendation-rec-b')).not.toBeInTheDocument();
    expect(screen.getByTestId('recommendation-rec-a')).toBeInTheDocument();
  });

  it('filters client-side by minimum confidence', () => {
    mockList.mockReturnValue(listResult([recA, recB]) as never);
    renderPage();
    fireEvent.change(screen.getByLabelText('Filter by minimum confidence'), {
      target: { value: '0.8' },
    });
    expect(screen.queryByTestId('recommendation-rec-b')).not.toBeInTheDocument();
  });

  it('opens the detail view from a card and returns to the list', async () => {
    mockList.mockReturnValue(listResult([recA]) as never);
    mockDetail.mockImplementation(((id: string | null) =>
      id === 'rec-a'
        ? ({ data: recA, isLoading: false, isError: false } as never)
        : ({ data: undefined, isLoading: false, isError: false } as never)) as never);
    renderPage();

    fireEvent.click(screen.getByRole('button', { name: recA.title }));
    expect(
      await screen.findByTestId('recommendation-detail-rec-a'),
    ).toBeInTheDocument();
    expect(screen.queryByRole('list', { name: 'Recommendations' }))
      .not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /back to list/i }));
    expect(
      screen.getByRole('list', { name: 'Recommendations' }),
    ).toBeInTheDocument();
  });

  it('shows the observation gate note while the period is running', () => {
    mockList.mockReturnValue(listResult([]) as never);
    mockOnboarding.mockReturnValue({
      data: {
        onboarding_complete: true,
        observation_days_remaining: 5,
        observation_days: 7,
        observation_elapsed_days: 2,
        observation_complete: false,
        event_count: 12,
      },
      isLoading: false,
      isError: false,
    } as never);
    renderPage();
    expect(screen.getByTestId('observation-gate-note')).toHaveTextContent(
      /still observing/i,
    );
  });

  it('triggers generation from the Generate now button', () => {
    const mutate = vi.fn();
    mockList.mockReturnValue(listResult([]) as never);
    mockGenerate.mockReturnValue({
      mutate,
      isPending: false,
      isSuccess: false,
      isError: false,
      data: undefined,
    } as never);
    renderPage();
    fireEvent.click(screen.getByTestId('generate-recommendations'));
    expect(mutate).toHaveBeenCalledTimes(1);
  });

  it('triggers a profile build from the Build/refresh profile button', () => {
    const mutate = vi.fn();
    mockList.mockReturnValue(listResult([]) as never);
    mockBuildProfile.mockReturnValue({
      mutate,
      isPending: false,
      isSuccess: true,
      isError: false,
      data: undefined,
    } as never);
    renderPage();
    fireEvent.click(screen.getByTestId('build-profile'));
    expect(mutate).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId('build-result')).toBeInTheDocument();
  });

  it('surfaces the server error detail when generation fails', () => {
    mockList.mockReturnValue(listResult([]) as never);
    mockGenerate.mockReturnValue({
      mutate: vi.fn(),
      isPending: false,
      isSuccess: false,
      isError: true,
      error: {
        response: { data: { detail: 'AI is disabled in configuration' } },
      },
      data: undefined,
    } as never);
    renderPage();
    expect(screen.getByTestId('generate-error')).toHaveTextContent(
      'AI is disabled in configuration',
    );
  });

  it('explains timeouts with a wait-and-retry message', () => {
    mockList.mockReturnValue(listResult([]) as never);
    mockGenerate.mockReturnValue({
      mutate: vi.fn(),
      isPending: false,
      isSuccess: false,
      isError: true,
      error: { code: 'ECONNABORTED' },
      data: undefined,
    } as never);
    renderPage();
    expect(screen.getByTestId('generate-error')).toHaveTextContent(
      /several minutes on CPU/,
    );
  });
});

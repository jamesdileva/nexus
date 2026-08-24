import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import type { RecommendationData } from '../api/recommendations';
import RecommendationPreview from './RecommendationPreview';

function makeRec(overrides: Partial<RecommendationData>): RecommendationData {
  return {
    id: 'rec-1',
    title: 'Batch your morning checks',
    description: 'You switch apps 24 times before 10am.',
    category: 'automation',
    evidence: ['excessive_switching: 2026-08-20 14:00'],
    confidence: 0.9,
    potential_benefit: '~3 hours/month saved',
    status: 'new',
    dismissed_reason: null,
    created_at: '2026-08-24T08:00:00Z',
    updated_at: '2026-08-24T08:00:00Z',
    ...overrides,
  };
}

function renderPreview(ui: React.ReactElement) {
  return render(<MemoryRouter>{ui}</MemoryRouter>);
}

describe('RecommendationPreview', () => {
  it('renders at most three recommendation cards', () => {
    const recs = [1, 2, 3, 4].map((n) =>
      makeRec({ id: `rec-${n}`, title: `Rec ${n}` }),
    );
    renderPreview(<RecommendationPreview recommendations={recs} totalNew={9} />);
    ['rec-1', 'rec-2', 'rec-3'].forEach((id) => {
      expect(screen.getByTestId(`recommendation-${id}`)).toBeInTheDocument();
    });
    expect(screen.queryByTestId('recommendation-rec-4')).not.toBeInTheDocument();
  });

  it('links to the full list using the new count', () => {
    const recs = [makeRec({}), makeRec({ id: 'rec-2' })];
    renderPreview(<RecommendationPreview recommendations={recs} totalNew={2} />);
    expect(screen.getByRole('link', { name: /view all \(2\)/i })).toHaveAttribute(
      'href',
      '/recommendations',
    );
  });

  it('falls back to the preview length when no total is given', () => {
    const recs = [makeRec({})];
    renderPreview(<RecommendationPreview recommendations={recs} />);
    expect(screen.getByRole('link', { name: /view all \(1\)/i })).toHaveAttribute(
      'href',
      '/recommendations',
    );
  });

  it('shows the pre-observation empty state', () => {
    renderPreview(<RecommendationPreview recommendations={[]} />);
    expect(
      screen.getByText(/observation period completes/i),
    ).toBeInTheDocument();
  });
});

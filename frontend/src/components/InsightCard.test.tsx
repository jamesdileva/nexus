import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { InsightData } from '../api/analysis';
import InsightCard from './InsightCard';

const insight: InsightData = {
  id: 'ins-1',
  title: 'Fragmented mornings',
  description: 'Frequent app switching during morning hours breaks focus.',
  category: 'workflow_improvement',
  evidence_ref: ['excessive_switching', 'Development'],
  created_at: '2026-08-24T10:00:00Z',
};

describe('InsightCard', () => {
  it('renders title and description', () => {
    render(<InsightCard insight={insight} />);
    expect(screen.getByTestId('insight-ins-1')).toBeInTheDocument();
    expect(screen.getByText('Fragmented mornings')).toBeInTheDocument();
    expect(
      screen.getByText('Frequent app switching during morning hours breaks focus.'),
    ).toBeInTheDocument();
  });

  it('renders the human-readable category label with data attribute', () => {
    render(<InsightCard insight={insight} />);
    expect(screen.getByText('Workflow Improvement')).toHaveAttribute(
      'data-category',
      'workflow_improvement',
    );
  });

  it('renders evidence references without underscores', () => {
    render(<InsightCard insight={insight} />);
    expect(screen.getByTestId('insight-evidence')).toBeInTheDocument();
    expect(screen.getByText('excessive switching')).toBeInTheDocument();
    expect(screen.getByText('Development')).toBeInTheDocument();
  });

  it('omits the evidence list when there are no references', () => {
    render(<InsightCard insight={{ ...insight, evidence_ref: [] }} />);
    expect(screen.queryByTestId('insight-evidence')).not.toBeInTheDocument();
  });

  it('maps each category to its badge style', () => {
    for (const category of ['app_idea', 'automation'] as const) {
      render(<InsightCard insight={{ ...insight, id: `ins-${category}`, category }} />);
    }
    expect(screen.getByText('App Idea')).toHaveAttribute('data-category', 'app_idea');
    expect(screen.getByText('Automation')).toHaveAttribute(
      'data-category',
      'automation',
    );
  });

  it('shows the confidence percentage when present', () => {
    render(<InsightCard insight={{ ...insight, confidence: 0.72 }} />);
    expect(screen.getByTestId('insight-confidence')).toHaveTextContent(
      'Confidence: 72%',
    );
  });

  it('omits confidence for legacy insights without one', () => {
    render(<InsightCard insight={insight} />);
    expect(screen.queryByTestId('insight-confidence')).not.toBeInTheDocument();
  });

  it('omits confidence when it is zero', () => {
    render(<InsightCard insight={{ ...insight, confidence: 0 }} />);
    expect(screen.queryByTestId('insight-confidence')).not.toBeInTheDocument();
  });

  it('marks predictive insights with a Predicted badge', () => {
    render(<InsightCard insight={{ ...insight, predictive: true }} />);
    expect(screen.getByTestId('insight-predictive-ins-1')).toHaveTextContent(
      'Predicted',
    );
  });

  it('does not mark historical insights as predicted', () => {
    render(<InsightCard insight={{ ...insight, predictive: false }} />);
    expect(
      screen.queryByTestId('insight-predictive-ins-1'),
    ).not.toBeInTheDocument();
  });

  it('marks insights created within 24h with a New badge', () => {
    render(
      <InsightCard
        insight={{ ...insight, created_at: new Date().toISOString() }}
      />,
    );
    expect(screen.getByTestId('insight-fresh-ins-1')).toHaveTextContent(
      'New',
    );
  });

  it('omits the New badge for older insights', () => {
    render(<InsightCard insight={insight} />);
    expect(screen.queryByTestId('insight-fresh-ins-1')).not.toBeInTheDocument();
  });
});

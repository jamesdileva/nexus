import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import WorkflowCard, {
  ConfidenceBadge,
  consistencyPercent,
  confidenceTone,
} from './WorkflowCard';
import type { Workflow } from '../api/behavior';

const base: Workflow = {
  id: 'wf-1',
  name: 'Morning triage',
  sequence: ['Slack', 'Gmail', 'Calendar'],
  frequency: 12,
  consistency: 0.85,
  confidence: 0.9,
  first_seen: '2026-08-01T08:00:00Z',
  last_seen: '2026-08-20T08:00:00Z',
};

describe('confidenceTone', () => {
  it('maps thresholds to tones per acceptance criteria', () => {
    expect(confidenceTone(0.8)).toBe('green');
    expect(confidenceTone(1)).toBe('green');
    expect(confidenceTone(0.79)).toBe('yellow');
    expect(confidenceTone(0.6)).toBe('yellow');
    expect(confidenceTone(0.59)).toBe('gray');
    expect(confidenceTone(0)).toBe('gray');
  });
});

describe('consistencyPercent', () => {
  it('converts to an integer percentage clamped to 0-100', () => {
    expect(consistencyPercent(0.855)).toBe(86);
    expect(consistencyPercent(2)).toBe(100);
    expect(consistencyPercent(-0.5)).toBe(0);
  });
});

describe('ConfidenceBadge', () => {
  it('renders the percentage with its tone', () => {
    render(<ConfidenceBadge confidence={0.9} />);
    const badge = screen.getByTestId('confidence-badge');
    expect(badge).toHaveTextContent('90%');
    expect(badge).toHaveAttribute('data-tone', 'green');
  });
});

describe('WorkflowCard', () => {
  it('shows name, frequency and timeline sequence', () => {
    render(<WorkflowCard workflow={base} />);
    expect(screen.getByTestId('workflow-wf-1')).toBeInTheDocument();
    expect(screen.getByText('Morning triage')).toBeInTheDocument();
    expect(screen.getByText(/12x/)).toBeInTheDocument();
    expect(screen.getByTestId('workflow-timeline')).toBeInTheDocument();
    expect(screen.getByText('Slack')).toBeInTheDocument();
    expect(screen.getByText('Gmail')).toBeInTheDocument();
    expect(screen.getByText('Calendar')).toBeInTheDocument();
  });

  it('renders the consistency bar at the workflow value', () => {
    render(<WorkflowCard workflow={base} />);
    expect(screen.getByTestId('consistency-bar').style.width).toBe('85%');
    expect(
      screen.getByLabelText('Consistency for Morning triage'),
    ).toHaveTextContent('85%');
  });

  it('colors the badge yellow in the mid band', () => {
    render(<WorkflowCard workflow={{ ...base, confidence: 0.7 }} />);
    expect(screen.getByTestId('confidence-badge')).toHaveAttribute(
      'data-tone',
      'yellow',
    );
  });

  it('colors the badge gray below 0.6', () => {
    render(<WorkflowCard workflow={{ ...base, confidence: 0.4 }} />);
    expect(screen.getByTestId('confidence-badge')).toHaveAttribute(
      'data-tone',
      'gray',
    );
  });
});

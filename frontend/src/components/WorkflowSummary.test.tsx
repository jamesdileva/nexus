import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { Workflow } from '../api/behavior';
import WorkflowSummary from './WorkflowSummary';

function makeWorkflow(overrides: Partial<Workflow>): Workflow {
  return {
    id: 'wf-1',
    name: 'Morning triage',
    sequence: ['Code.exe', 'Chrome.exe'],
    frequency: 12,
    consistency: 0.9,
    confidence: 0.85,
    first_seen: '2026-08-01T09:00:00Z',
    last_seen: '2026-08-20T09:00:00Z',
    ...overrides,
  };
}

describe('WorkflowSummary', () => {
  it('renders a card per detected workflow with its frequency', () => {
    const workflows = [
      makeWorkflow({}),
      makeWorkflow({
        id: 'wf-2',
        name: 'Research sweep',
        sequence: ['Chrome.exe'],
        frequency: 4,
      }),
    ];
    render(<WorkflowSummary workflows={workflows} />);
    expect(screen.getByTestId('workflow-wf-1')).toBeInTheDocument();
    expect(screen.getByTestId('workflow-wf-2')).toBeInTheDocument();
    expect(screen.getByText(/Seen 12x/)).toBeInTheDocument();
    expect(screen.getByText(/Seen 4x/)).toBeInTheDocument();
  });

  it('orders cards by descending frequency', () => {
    const workflows = [
      makeWorkflow({ id: 'wf-low', name: 'Rare flow', frequency: 2 }),
      makeWorkflow({ id: 'wf-high', name: 'Busy flow', frequency: 20 }),
    ];
    render(<WorkflowSummary workflows={workflows} />);
    const first = screen.getByTestId('workflow-wf-high');
    const second = screen.getByTestId('workflow-wf-low');
    expect(
      first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it('shows an empty state before any workflow is detected', () => {
    render(<WorkflowSummary workflows={[]} />);
    expect(screen.getByText('No workflows detected yet.')).toBeInTheDocument();
  });
});

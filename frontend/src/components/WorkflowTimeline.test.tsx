import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import WorkflowTimeline from './WorkflowTimeline';

describe('WorkflowTimeline', () => {
  it('renders each app as an ordered step', () => {
    render(<WorkflowTimeline sequence={['Slack', 'Gmail', 'Calendar']} />);
    const timeline = screen.getByTestId('workflow-timeline');
    expect(timeline).toBeInTheDocument();
    expect(timeline.children).toHaveLength(3);
    expect(screen.getByLabelText('Step 1: Slack')).toBeInTheDocument();
    expect(screen.getByLabelText('Step 2: Gmail')).toBeInTheDocument();
    expect(screen.getByLabelText('Step 3: Calendar')).toBeInTheDocument();
  });

  it('renders nothing meaningful when the sequence is empty', () => {
    render(<WorkflowTimeline sequence={[]} />);
    expect(screen.getByTestId('workflow-timeline').children).toHaveLength(0);
  });

  it('shows a single step without separators', () => {
    render(<WorkflowTimeline sequence={['Terminal']} />);
    expect(screen.getByLabelText('Step 1: Terminal')).toBeInTheDocument();
    expect(screen.queryByText('→')).not.toBeInTheDocument();
  });
});

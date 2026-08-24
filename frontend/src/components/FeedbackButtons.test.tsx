import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import FeedbackButtons from './FeedbackButtons';

describe('FeedbackButtons', () => {
  it('renders the three rating buttons and comment field', () => {
    render(<FeedbackButtons recommendationId="rec-1" onSubmit={vi.fn()} />);
    expect(screen.getByRole('button', { name: 'Useful' })).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'Not Useful' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ignore' })).toBeInTheDocument();
    expect(screen.getByLabelText(/comment/i)).toHaveValue('');
  });

  it('submits the chosen rating without a comment by default', () => {
    const onSubmit = vi.fn();
    render(<FeedbackButtons recommendationId="rec-1" onSubmit={onSubmit} />);
    fireEvent.click(screen.getByRole('button', { name: 'Useful' }));
    expect(onSubmit).toHaveBeenCalledWith('useful', undefined);
  });

  it('includes the typed comment in the submission', () => {
    const onSubmit = vi.fn();
    render(<FeedbackButtons recommendationId="rec-2" onSubmit={onSubmit} />);
    fireEvent.change(screen.getByLabelText(/comment/i), {
      target: { value: 'too noisy' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Not Useful' }));
    expect(onSubmit).toHaveBeenCalledWith('not_useful', 'too noisy');
  });

  it('clears the comment after submitting', () => {
    const onSubmit = vi.fn();
    render(<FeedbackButtons recommendationId="rec-1" onSubmit={onSubmit} />);
    fireEvent.change(screen.getByLabelText(/comment/i), {
      target: { value: 'ok' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Ignore' }));
    expect(screen.getByLabelText(/comment/i)).toHaveValue('');
  });

  it('disables all buttons while submission is pending', () => {
    render(
      <FeedbackButtons
        recommendationId="rec-1"
        onSubmit={vi.fn()}
        disabled
      />,
    );
    for (const name of ['Useful', 'Not Useful', 'Ignore']) {
      expect(screen.getByRole('button', { name })).toBeDisabled();
    }
  });
});

import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import {
  RecommendationProvider,
  useRecommendationContext,
} from './RecommendationContext';

function Probe() {
  const { selectedId, select } = useRecommendationContext();
  return (
    <div>
      <span data-testid="selected">{selectedId ?? 'none'}</span>
      <button type="button" onClick={() => select('rec-9')}>
        open
      </button>
      <button type="button" onClick={() => select(null)}>
        close
      </button>
    </div>
  );
}

describe('RecommendationContext', () => {
  it('starts with no selection', () => {
    render(
      <RecommendationProvider>
        <Probe />
      </RecommendationProvider>,
    );
    expect(screen.getByTestId('selected')).toHaveTextContent('none');
  });

  it('selects and clears the focused recommendation id', async () => {
    render(
      <RecommendationProvider>
        <Probe />
      </RecommendationProvider>,
    );
    fireEvent.click(screen.getByRole('button', { name: 'open' }));
    expect(screen.getByTestId('selected')).toHaveTextContent('rec-9');
    fireEvent.click(screen.getByRole('button', { name: 'close' }));
    expect(screen.getByTestId('selected')).toHaveTextContent('none');
  });

  it('throws when used outside the provider', () => {
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});
    expect(() => render(<Probe />)).toThrow(
      /useRecommendationContext must be used within a RecommendationProvider/,
    );
    spy.mockRestore();
  });
});

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchAiStatus } from '../api/ai';
import AIStatusIndicator from './AIStatusIndicator';

vi.mock('../api/ai', async () => {
  const actual = await vi.importActual<typeof import('../api/ai')>(
    '../api/ai',
  );
  return { ...actual, fetchAiStatus: vi.fn() };
});

const mockFetchAiStatus = vi.mocked(fetchAiStatus);

function renderWithProviders(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>{ui}</QueryClientProvider>,
  );
}

beforeEach(() => {
  mockFetchAiStatus.mockReset();
});

describe('AIStatusIndicator', () => {
  it('shows loading state while fetching', () => {
    mockFetchAiStatus.mockReturnValue(new Promise(() => {}));
    renderWithProviders(<AIStatusIndicator />);
    expect(screen.getByRole('status')).toHaveTextContent(
      'Checking AI status…',
    );
  });

  it('shows error state when the API fails', async () => {
    mockFetchAiStatus.mockRejectedValue(new Error('network down'));
    renderWithProviders(<AIStatusIndicator />);
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent(
        'AI status unavailable.',
      ),
    );
  });

  it('reports disabled AI', async () => {
    mockFetchAiStatus.mockResolvedValue({
      enabled: false,
      available: false,
      endpoint: 'http://127.0.0.1:11434',
      model: 'llama3',
      models: [],
    });
    renderWithProviders(<AIStatusIndicator />);
    await waitFor(() =>
      expect(screen.getByTestId('ai-status')).toHaveTextContent('AI disabled'),
    );
  });

  it('shows green dot and model when Ollama is reachable', async () => {
    mockFetchAiStatus.mockResolvedValue({
      enabled: true,
      available: true,
      endpoint: 'http://127.0.0.1:11434',
      model: 'llama3',
      models: ['llama3'],
    });
    renderWithProviders(<AIStatusIndicator />);
    await waitFor(() =>
      expect(screen.getByTestId('ai-status')).toHaveTextContent(
        'Local AI ready (llama3)',
      ),
    );
    expect(screen.getByTestId('ai-status-dot')).toHaveStyle({
      color: '#16a34a',
    });
  });

  it('shows offline state when enabled but unreachable', async () => {
    mockFetchAiStatus.mockResolvedValue({
      enabled: true,
      available: false,
      endpoint: 'http://127.0.0.1:11434',
      model: 'llama3',
      models: [],
    });
    renderWithProviders(<AIStatusIndicator />);
    await waitFor(() =>
      expect(screen.getByTestId('ai-status')).toHaveTextContent(
        'Ollama offline',
      ),
    );
    expect(screen.getByTestId('ai-status-dot')).toHaveStyle({
      color: '#dc2626',
    });
  });
});

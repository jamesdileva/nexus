import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchWorkflows, type Workflow } from '../api/behavior';
import Workflows from './Workflows';

vi.mock('../api/behavior', async () => {
  const actual =
    await vi.importActual<typeof import('../api/behavior')>('../api/behavior');
  return {
    ...actual,
    fetchWorkflows: vi.fn(),
  };
});

const mockWorkflows = vi.mocked(fetchWorkflows);

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );
  };
}

const sample: Workflow[] = [
  {
    id: 'wf-1',
    name: 'Morning triage',
    sequence: ['Slack', 'Gmail'],
    frequency: 12,
    consistency: 0.85,
    confidence: 0.9,
    first_seen: '2026-08-01T08:00:00Z',
    last_seen: '2026-08-20T08:00:00Z',
  },
];

beforeEach(() => {
  mockWorkflows.mockReset();
});

describe('Workflows page', () => {
  it('shows a loading state while fetching', () => {
    mockWorkflows.mockReturnValue(new Promise(() => {}));
    render(<Workflows />, { wrapper: createWrapper() });
    expect(screen.getByRole('status')).toHaveTextContent(/loading/i);
  });

  it('shows an error state when the backend is unreachable', async () => {
    mockWorkflows.mockRejectedValue(new Error('connection refused'));
    render(<Workflows />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByRole('alert')).toBeInTheDocument(),
    );
  });

  it('lists detected workflows with their details', async () => {
    mockWorkflows.mockResolvedValue({ workflows: sample });
    render(<Workflows />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByTestId('workflow-wf-1')).toBeInTheDocument(),
    );
    expect(screen.getByText('Morning triage')).toBeInTheDocument();
    expect(screen.getByTestId('consistency-bar').style.width).toBe('85%');
    expect(screen.getByTestId('confidence-badge')).toHaveAttribute(
      'data-tone',
      'green',
    );
  });

  it('shows an empty state before any pattern is detected', async () => {
    mockWorkflows.mockResolvedValue({ workflows: [] });
    render(<Workflows />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByText('No workflows detected yet.')).toBeInTheDocument(),
    );
  });
});

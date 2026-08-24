import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  fetchBookmarks,
  fetchSearchCategories,
  fetchTopDomains,
} from '../api/browser';
import { BrowserProvider } from '../contexts/BrowserContext';
import BrowserIntelligence from './BrowserIntelligence';

vi.mock('../api/browser', async () => {
  const actual =
    await vi.importActual<typeof import('../api/browser')>('../api/browser');
  return {
    ...actual,
    fetchTopDomains: vi.fn(),
    fetchBookmarks: vi.fn(),
    fetchSearchCategories: vi.fn(),
  };
});

const mockDomains = vi.mocked(fetchTopDomains);
const mockBookmarks = vi.mocked(fetchBookmarks);
const mockCategories = vi.mocked(fetchSearchCategories);

function createWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <QueryClientProvider client={client}>
        <BrowserProvider>{children}</BrowserProvider>
      </QueryClientProvider>
    );
  };
}

beforeEach(() => {
  mockDomains.mockReset();
  mockBookmarks.mockReset();
  mockCategories.mockReset();
});

describe('BrowserIntelligence page', () => {
  it('shows a loading state while fetching', () => {
    mockDomains.mockReturnValue(new Promise(() => {}));
    mockBookmarks.mockReturnValue(new Promise(() => {}));
    mockCategories.mockReturnValue(new Promise(() => {}));
    render(<BrowserIntelligence />, { wrapper: createWrapper() });
    expect(screen.getByRole('status')).toHaveTextContent(/loading/i);
  });

  it('shows an error state when the backend is unreachable', async () => {
    mockDomains.mockRejectedValue(new Error('connection refused'));
    render(<BrowserIntelligence />, { wrapper: createWrapper() });
    await waitFor(() =>
      expect(screen.getByRole('alert')).toBeInTheDocument(),
    );
  });

  it('lists domains, search categories and clickable bookmarks', async () => {
    mockDomains.mockResolvedValue({
      domains: [
        { domain: 'github.com', visit_count: 30, avg_duration_ms: 60_000 },
      ],
    });
    mockCategories.mockResolvedValue({
      categories: [{ category: 'Development', count: 9 }],
    });
    mockBookmarks.mockResolvedValue({
      bookmarks: [{ title: 'Nexus repo', domain: 'github.com' }],
    });
    render(<BrowserIntelligence />, { wrapper: createWrapper() });

    await waitFor(() =>
      expect(screen.getByTestId('domain-bar-github.com')).toBeInTheDocument(),
    );
    const link = screen.getByRole('link', { name: 'Nexus repo' });
    expect(link).toHaveAttribute('href', 'https://github.com');
    expect(screen.getByText('Development — 9 (100%)')).toBeInTheDocument();
  });

  it('shows empty states before any browser data exists', async () => {
    mockDomains.mockResolvedValue({ domains: [] });
    mockCategories.mockResolvedValue({ categories: [] });
    mockBookmarks.mockResolvedValue({ bookmarks: [] });
    render(<BrowserIntelligence />, { wrapper: createWrapper() });

    expect(await screen.findByText(/no browsing recorded/i)).toBeInTheDocument();
    expect(screen.getByText(/no search activity recorded/i)).toBeInTheDocument();
    expect(screen.getByText('No bookmarks stored yet.')).toBeInTheDocument();
  });
});

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  deleteAllData,
  exportAllData,
} from '../api/export';
import DataExporter from './DataExporter';

vi.mock('../api/export', async () => {
  const actual =
    await vi.importActual<typeof import('../api/export')>('../api/export');
  return {
    ...actual,
    exportAllData: vi.fn(),
    deleteAllData: vi.fn(),
  };
});

const mockExport = vi.mocked(exportAllData);
const mockDelete = vi.mocked(deleteAllData);

function renderComponent() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <DataExporter />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  window.URL.createObjectURL = vi.fn(() => 'blob:mock');
  window.URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
});

describe('DataExporter', () => {
  it('exports all data and triggers a JSON download', async () => {
    mockExport.mockResolvedValue({ users: [{ id: 'u1' }], activity_events: [] });
    renderComponent();

    fireEvent.click(screen.getByRole('button', { name: 'Export Data' }));

    await waitFor(() => {
      expect(mockExport).toHaveBeenCalledTimes(1);
    });
    expect(HTMLAnchorElement.prototype.click).toHaveBeenCalledTimes(1);
    expect(await screen.findByText(/Export complete/)).toHaveTextContent(
      /nexus-export-.*\.json/,
    );
  });

  it('surfaces export failures', async () => {
    mockExport.mockRejectedValue(new Error('backend down'));
    renderComponent();

    fireEvent.click(screen.getByRole('button', { name: 'Export Data' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not export your data.',
    );
  });

  it('requires confirmation before deleting', async () => {
    renderComponent();

    fireEvent.click(screen.getByRole('button', { name: 'Delete All Data' }));

    expect(mockDelete).not.toHaveBeenCalled();
    expect(
      screen.getByRole('button', { name: 'Yes, delete everything' }),
    ).toBeInTheDocument();
  });

  it('cancelling the confirmation keeps data intact', () => {
    renderComponent();

    fireEvent.click(screen.getByRole('button', { name: 'Delete All Data' }));
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));

    expect(mockDelete).not.toHaveBeenCalled();
    expect(
      screen.queryByRole('button', { name: 'Yes, delete everything' }),
    ).not.toBeInTheDocument();
  });

  it('deletes everything after explicit confirmation', async () => {
    mockDelete.mockResolvedValue({ status: 'deleted', counts: {} });
    renderComponent();

    fireEvent.click(screen.getByRole('button', { name: 'Delete All Data' }));
    fireEvent.click(
      screen.getByRole('button', { name: 'Yes, delete everything' }),
    );

    await waitFor(() => {
      expect(mockDelete).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByText(/All data deleted/)).toBeInTheDocument();
  });

  it('surfaces delete failures', async () => {
    mockDelete.mockRejectedValue(new Error('backend down'));
    renderComponent();

    fireEvent.click(screen.getByRole('button', { name: 'Delete All Data' }));
    fireEvent.click(
      screen.getByRole('button', { name: 'Yes, delete everything' }),
    );

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not delete your data.',
    );
  });
});

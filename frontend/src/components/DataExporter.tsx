import { useState } from 'react';
import { type ExportData } from '../api/export';
import { useDeleteAllData, useExportData } from '../hooks/useDataControls';

function downloadExport(exported: ExportData): string {
  const blob = new Blob([JSON.stringify(exported, null, 2)], {
    type: 'application/json',
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  const filename = `nexus-export-${new Date().toISOString().slice(0, 10)}.json`;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
  return filename;
}

export default function DataExporter() {
  const exportData = useExportData();
  const deleteData = useDeleteAllData();
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [downloadName, setDownloadName] = useState<string | null>(null);

  async function handleExport() {
    setDownloadName(null);
    try {
      const exported = await exportData.mutateAsync();
      setDownloadName(downloadExport(exported));
    } catch {
      // Errors are surfaced through the mutation error states below.
    }
  }

  return (
    <section aria-labelledby="data-controls-heading">
      <h2 id="data-controls-heading">Data controls</h2>
      <p>Your data belongs to you. Export it or delete it at any time.</p>

      <button
        type="button"
        onClick={handleExport}
        disabled={exportData.isPending}
      >
        {exportData.isPending ? 'Exporting…' : 'Export Data'}
      </button>
      {exportData.isPending && <p role="status">Preparing your export…</p>}
      {downloadName && (
        <p role="status">Export complete - saved as {downloadName}.</p>
      )}
      {exportData.isError && (
        <p role="alert">
          Could not export your data. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}

      {!confirmingDelete ? (
        <button
          type="button"
          onClick={() => setConfirmingDelete(true)}
          disabled={deleteData.isPending}
        >
          Delete All Data
        </button>
      ) : (
        <p>
          Delete every collected event, recommendation and setting? This
          cannot be undone.{' '}
          <button type="button" onClick={() => deleteData.mutate()}>
            Yes, delete everything
          </button>{' '}
          <button type="button" onClick={() => setConfirmingDelete(false)}>
            Cancel
          </button>
        </p>
      )}
      {deleteData.isPending && <p role="status">Deleting all data…</p>}
      {deleteData.isSuccess && (
        <p role="status">
          All data deleted - observation restarts from onboarding.
        </p>
      )}
      {deleteData.isError && (
        <p role="alert">
          Could not delete your data. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}
    </section>
  );
}

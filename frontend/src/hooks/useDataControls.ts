import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  deleteAllData,
  exportAllData,
  type DeleteAllResult,
  type ExportData,
} from '../api/export';

export function useExportData() {
  return useMutation<ExportData, Error>({ mutationFn: exportAllData });
}

export function useDeleteAllData() {
  const queryClient = useQueryClient();
  return useMutation<DeleteAllResult, Error>({
    mutationFn: deleteAllData,
    onSuccess: () => {
      void queryClient.invalidateQueries();
    },
  });
}

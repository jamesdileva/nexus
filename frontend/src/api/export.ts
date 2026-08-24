import { api } from './activity';

export type ExportData = Record<string, unknown[]>;

export interface DeleteAllResult {
  status: string;
  counts: Record<string, number>;
}

export async function exportAllData(): Promise<ExportData> {
  const { data } = await api.post<ExportData>('/export');
  return data;
}

export async function deleteAllData(): Promise<DeleteAllResult> {
  const { data } = await api.delete<DeleteAllResult>('/data');
  return data;
}

import axios from 'axios';
import { API_BASE_URL } from './client';

export interface TopDomainEntry {
  domain: string;
  visit_count: number;
  avg_duration_ms: number;
}

export interface BookmarkEntry {
  title?: string | null;
  domain: string;
}

export interface SearchCategoryCount {
  category: string;
  count: number;
}

export interface TopDomainsData {
  domains: TopDomainEntry[];
}

export interface BookmarksData {
  bookmarks: BookmarkEntry[];
}

export interface SearchCategoriesData {
  categories: SearchCategoryCount[];
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 5000,
});

export async function fetchTopDomains(days = 7, limit = 10): Promise<TopDomainsData> {
  const { data } = await api.get<TopDomainsData>('/browser/domains/top', {
    params: { days, limit },
  });
  return data;
}

export async function fetchBookmarks(): Promise<BookmarksData> {
  const { data } = await api.get<BookmarksData>('/browser/bookmarks');
  return data;
}

export async function fetchSearchCategories(days = 7): Promise<SearchCategoriesData> {
  const { data } = await api.get<SearchCategoriesData>('/browser/search-queries', {
    params: { days },
  });
  return data;
}

import { useQuery } from '@tanstack/react-query';
import {
  fetchBookmarks,
  fetchSearchCategories,
  fetchTopDomains,
  type BookmarksData,
  type SearchCategoriesData,
  type TopDomainsData,
} from '../api/browser';

const REFRESH_INTERVAL_MS = 30_000;

export function useTopDomains(days = 7, limit = 10) {
  return useQuery<TopDomainsData, Error>({
    queryKey: ['browser', 'domains', days, limit],
    queryFn: () => fetchTopDomains(days, limit),
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

export function useBookmarks() {
  return useQuery<BookmarksData, Error>({
    queryKey: ['browser', 'bookmarks'],
    queryFn: fetchBookmarks,
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

export function useSearchCategories(days = 7) {
  return useQuery<SearchCategoriesData, Error>({
    queryKey: ['browser', 'categories', days],
    queryFn: () => fetchSearchCategories(days),
    refetchInterval: REFRESH_INTERVAL_MS,
  });
}

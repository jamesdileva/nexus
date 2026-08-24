import { useEffect } from 'react';
import {
  useBookmarks,
  useSearchCategories,
  useTopDomains,
} from '../hooks/useBrowser';
import { useBrowserContext } from '../contexts/BrowserContext';
import DomainBreakdown from '../components/DomainBreakdown';
import SearchCategoryChart from '../components/SearchCategoryChart';

export default function BrowserIntelligence() {
  const domains = useTopDomains();
  const bookmarks = useBookmarks();
  const categories = useSearchCategories();
  const { setDomains } = useBrowserContext();

  useEffect(() => {
    if (domains.data) {
      setDomains(domains.data);
    }
  }, [domains.data, setDomains]);

  return (
    <section aria-labelledby="browser-heading">
      <h1 id="browser-heading">Browser intelligence</h1>
      <p>Metadata only - no page content is stored.</p>

      {(domains.isLoading || bookmarks.isLoading || categories.isLoading) && (
        <p role="status">Loading browser data…</p>
      )}
      {(domains.isError || bookmarks.isError || categories.isError) && (
        <p role="alert">
          Could not load browser data. Is the backend running on 127.0.0.1:8000?
        </p>
      )}

      <h2>Top domains</h2>
      {domains.data && <DomainBreakdown domains={domains.data.domains} />}

      <h2>Search categories</h2>
      {categories.data && <SearchCategoryChart categories={categories.data.categories} />}

      <h2>Bookmarks</h2>
      {bookmarks.data && bookmarks.data.bookmarks.length > 0 && (
        <ul aria-label="Bookmarks">
          {bookmarks.data.bookmarks.map((bookmark) => (
            <li key={`${bookmark.domain}-${bookmark.title ?? ''}`}>
              <a
                href={`https://${bookmark.domain}`}
                target="_blank"
                rel="noreferrer"
              >
                {bookmark.title ?? bookmark.domain}
              </a>
            </li>
          ))}
        </ul>
      )}
      {bookmarks.data && bookmarks.data.bookmarks.length === 0 && (
        <p>No bookmarks stored yet.</p>
      )}
    </section>
  );
}

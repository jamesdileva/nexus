import { formatDurationMs } from '../api/activity';
import type { BrowserReportSection } from '../api/reports';

interface BrowserReportCardProps {
  browser: BrowserReportSection;
}

export default function BrowserReportCard({ browser }: BrowserReportCardProps) {
  const browsingEmpty =
    browser.visit_count === 0 &&
    browser.top_domains.length === 0 &&
    browser.search_categories.length === 0;

  return (
    <article aria-label="Browser report">
      <div className="stats">
        <div>
          <span>Browsing time</span>
          <strong>{formatDurationMs(browser.total_browsing_ms)}</strong>
        </div>
        <div>
          <span>Visits</span>
          <strong>{browser.visit_count}</strong>
        </div>
        <div>
          <span>Bookmarks</span>
          <strong>{browser.bookmark_count}</strong>
        </div>
      </div>

      {browsingEmpty && (
        <p>No browsing recorded for this period.</p>
      )}

      {browser.top_domains.length > 0 && (
        <>
          <h4>Top domains</h4>
          <ul>
            {browser.top_domains.map((domain) => (
              <li key={domain.domain}>
                {domain.domain} - {domain.visits} visit
                {domain.visits === 1 ? '' : 's'} -{' '}
                {formatDurationMs(domain.duration_ms)}
              </li>
            ))}
          </ul>
        </>
      )}

      {browser.search_categories.length > 0 && (
        <>
          <h4>Search categories</h4>
          <ul>
            {browser.search_categories.map((category) => (
              <li key={category.category}>
                {category.category} ({category.count})
              </li>
            ))}
          </ul>
        </>
      )}
    </article>
  );
}

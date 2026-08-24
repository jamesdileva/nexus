import type { TopDomainEntry } from '../api/browser';
import { BAR_COLORS } from './TimeUsageChart';

interface BrowserSummaryProps {
  domains: TopDomainEntry[];
}

export default function BrowserSummary({ domains }: BrowserSummaryProps) {
  if (domains.length === 0) {
    return <p>No browser activity recorded yet.</p>;
  }
  const sorted = [...domains].sort((a, b) => b.visit_count - a.visit_count);
  const totalVisits = sorted.reduce((sum, d) => sum + d.visit_count, 0);
  const max = sorted[0].visit_count;
  return (
    <>
      <div className="stats">
        <div>
          <span>Top domain (7d)</span>
          <strong data-testid="dashboard-top-domain">{sorted[0].domain}</strong>
        </div>
        <div>
          <span>Visits (7d)</span>
          <strong>{totalVisits}</strong>
        </div>
      </div>
      <ul aria-label="Top domains" style={{ listStyle: 'none', padding: 0 }}>
        {sorted.map((entry, index) => (
          <li
            key={entry.domain}
            data-testid={`browser-domain-${entry.domain}`}
            style={{ display: 'flex', alignItems: 'center', gap: 8 }}
          >
            <span
              style={{ width: 160, overflow: 'hidden', textOverflow: 'ellipsis' }}
            >
              {entry.domain}
            </span>
            <div style={{ flexGrow: 1 }}>
              <div
                role="presentation"
                style={{
                  width: `${max > 0 ? (entry.visit_count / max) * 100 : 0}%`,
                  height: 12,
                  background: BAR_COLORS[index % BAR_COLORS.length],
                }}
              />
            </div>
            <span style={{ whiteSpace: 'nowrap' }}>
              {entry.visit_count} {entry.visit_count === 1 ? 'visit' : 'visits'}
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}

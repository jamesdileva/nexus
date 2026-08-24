import type { TopDomainEntry } from '../api/browser';

interface DomainBreakdownProps {
  domains: TopDomainEntry[];
}

export default function DomainBreakdown({ domains }: DomainBreakdownProps) {
  if (domains.length === 0) {
    return <p>No browsing recorded for this period.</p>;
  }
  const sorted = [...domains].sort((a, b) => b.visit_count - a.visit_count);
  const max = sorted[0].visit_count || 1;
  return (
    <ul aria-label="Top domains" className="domain-breakdown">
      {sorted.map((entry) => (
        <li key={entry.domain} data-testid={`domain-${entry.domain}`}>
          <span className="domain-name">{entry.domain}</span>
          <span
            className="domain-bar"
            data-testid={`domain-bar-${entry.domain}`}
            style={{ width: `${Math.round((entry.visit_count / max) * 100)}%` }}
          />
          <span className="domain-visits">{entry.visit_count}</span>
        </li>
      ))}
    </ul>
  );
}

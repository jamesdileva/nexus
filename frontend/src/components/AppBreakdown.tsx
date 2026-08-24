import { formatDurationMs, type AppBreakdownEntry } from '../api/activity';

interface AppBreakdownProps {
  data: AppBreakdownEntry[];
}

export default function AppBreakdown({ data }: AppBreakdownProps) {
  if (data.length === 0) {
    return <p>No applications recorded for this period.</p>;
  }
  const sorted = [...data].sort((a, b) => b.total_ms - a.total_ms);
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Application</th>
          <th scope="col">Category</th>
          <th scope="col">Time</th>
          <th scope="col">Share</th>
        </tr>
      </thead>
      <tbody>
        {sorted.map((entry) => (
          <tr key={entry.application}>
            <td>{entry.application}</td>
            <td>{entry.category ?? 'Uncategorized'}</td>
            <td>{formatDurationMs(entry.total_ms)}</td>
            <td>{entry.percentage.toFixed(1)}%</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

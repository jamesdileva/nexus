import { formatDurationMs, type AppBreakdownEntry } from '../api/activity';

interface TimeUsageChartProps {
  data: AppBreakdownEntry[];
  height?: number;
  showPercentages?: boolean;
}

export default function TimeUsageChart({
  data,
  height = 16,
  showPercentages = false,
}: TimeUsageChartProps) {
  if (data.length === 0) {
    return <p>No activity recorded for this period.</p>;
  }
  const sorted = [...data].sort((a, b) => b.total_ms - a.total_ms);
  const max = sorted[0].total_ms;
  return (
    <div className="time-usage-chart" aria-label="Time spent by application">
      {sorted.map((entry) => (
        <div
          key={entry.application}
          data-testid={`chart-row-${entry.application}`}
          style={{ display: 'flex', alignItems: 'center', gap: 8 }}
        >
          <span style={{ width: 140, overflow: 'hidden', textOverflow: 'ellipsis' }}>
            {entry.application}
          </span>
          <div style={{ flexGrow: 1 }}>
            <div
              style={{
                width: `${max > 0 ? (entry.total_ms / max) * 100 : 0}%`,
                height,
                background: '#4a90d9',
              }}
            />
          </div>
          <span style={{ whiteSpace: 'nowrap' }}>
            {formatDurationMs(entry.total_ms)}
            {showPercentages ? ` (${entry.percentage.toFixed(1)}%)` : ''}
          </span>
        </div>
      ))}
    </div>
  );
}

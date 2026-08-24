import { formatDurationMs, type AppBreakdownEntry } from '../api/activity';

export const BAR_COLORS = [
  '#4a90d9',
  '#16a34a',
  '#f59e0b',
  '#8b5cf6',
  '#ef4444',
  '#0ea5e9',
];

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
      {sorted.map((entry, index) => (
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
              data-testid={`chart-bar-${entry.application}`}
              style={{
                width: `${max > 0 ? (entry.total_ms / max) * 100 : 0}%`,
                height,
                background: BAR_COLORS[index % BAR_COLORS.length],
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

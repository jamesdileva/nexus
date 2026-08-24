import type { FrictionSignal } from '../api/behavior';

const SWITCHING_CONTEXT_RE = /(\d{4}-\d{2}-\d{2}) (\d{2}):00/;
const HOURS_PER_DAY = 24;

const EMPTY_COLOR = '#f1f5f9';
const LOW_COLOR = '#e2e8f0';
const MEDIUM_COLOR = '#f59e0b';
const HIGH_COLOR = '#dc2626';

/** Per-day map of hour -> switch count for excessive_switching signals. */
export function switchingByHour(
  points: FrictionSignal[],
): Map<string, Map<number, number>> {
  const days = new Map<string, Map<number, number>>();
  for (const point of points) {
    if (point.type !== 'excessive_switching') continue;
    const match = SWITCHING_CONTEXT_RE.exec(point.context);
    if (!match) continue;
    const [, day, hour] = match;
    const hours = days.get(day) ?? new Map<number, number>();
    hours.set(Number(hour), Math.max(hours.get(Number(hour)) ?? 0, point.count));
    days.set(day, hours);
  }
  return new Map([...days.entries()].sort(([a], [b]) => a.localeCompare(b)));
}

function cellColor(count: number): string {
  if (count === 0) return EMPTY_COLOR;
  if (count > 20) return HIGH_COLOR;
  if (count > 10) return MEDIUM_COLOR;
  return LOW_COLOR;
}

export default function FrictionHeatmap({
  points,
}: {
  points: FrictionSignal[];
}) {
  const byDay = switchingByHour(points);

  if (byDay.size === 0) {
    return <p>No switching intensity recorded yet.</p>;
  }

  return (
    <div
      data-testid="friction-heatmap"
      role="img"
      aria-label="Hourly app switching intensity heatmap"
    >
      {[...byDay.entries()].map(([day, hours]) => (
        <div key={day} style={{ alignItems: 'center', display: 'flex', gap: 2 }}>
          <span style={{ fontSize: '0.75rem', width: '5.5rem' }}>{day}</span>
          {Array.from({ length: HOURS_PER_DAY }, (_, hour) => {
            const count = hours.get(hour) ?? 0;
            return (
              <span
                key={hour}
                title={
                  count > 0
                    ? `${day} ${String(hour).padStart(2, '0')}:00 — ${count} switches`
                    : undefined
                }
                style={{
                  backgroundColor: cellColor(count),
                  borderRadius: 2,
                  display: 'inline-block',
                  height: '0.75rem',
                  width: '0.75rem',
                }}
              />
            );
          })}
        </div>
      ))}
    </div>
  );
}

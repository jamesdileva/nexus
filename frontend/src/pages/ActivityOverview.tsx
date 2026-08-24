import { formatDurationMs } from '../api/activity';
import TimeUsageChart from '../components/TimeUsageChart';
import AppBreakdown from '../components/AppBreakdown';
import { useActivityWindow } from '../contexts/ActivityContext';
import { useAppBreakdown, useHistory } from '../hooks/useActivity';

const DAY_OPTIONS = [1, 7, 30];

export default function ActivityOverview() {
  const { days, setDays } = useActivityWindow();
  const history = useHistory(days);
  const breakdown = useAppBreakdown(days);

  return (
    <section aria-labelledby="activity-heading">
      <h1 id="activity-heading">Activity Overview</h1>

      <label>
        Time window{' '}
        <select value={days} onChange={(e) => setDays(Number(e.target.value))}>
          {DAY_OPTIONS.map((option) => (
            <option key={option} value={option}>
              Last {option} day{option > 1 ? 's' : ''}
            </option>
          ))}
        </select>
      </label>

      {(history.isLoading || breakdown.isLoading) && (
        <p role="status">Loading activity data…</p>
      )}
      {(history.isError || breakdown.isError) && (
        <p role="alert">
          Could not load activity data. Is the backend running on 127.0.0.1:8000?
        </p>
      )}

      {breakdown.data && (
        <>
          <h2>Time by application</h2>
          <TimeUsageChart data={breakdown.data.breakdown} showPercentages />
          <h2>App breakdown</h2>
          <AppBreakdown data={breakdown.data.breakdown} />
        </>
      )}

      {history.data && (
        <>
          <h2>Daily totals</h2>
          <ul>
            {history.data.daily_totals.map((day) => (
              <li key={day.date}>
                {day.date}: {formatDurationMs(day.duration_ms)}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

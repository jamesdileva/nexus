import { useState } from 'react';
import { formatDurationMs } from '../api/activity';
import TimeUsageChart from '../components/TimeUsageChart';
import AppBreakdown from '../components/AppBreakdown';
import BrowserReportCard from '../components/BrowserReportCard';
import { useActivityWindow } from '../contexts/ActivityContext';
import { useAppBreakdown, useHistory } from '../hooks/useActivity';
import { useWeeklyReport } from '../hooks/useReports';

const DAY_OPTIONS = [1, 7, 30];

export default function ActivityOverview() {
  const { days, setDays } = useActivityWindow();
  const [tab, setTab] = useState<'activity' | 'browser'>('activity');
  const history = useHistory(days);
  const breakdown = useAppBreakdown(days);
  const weekly = useWeeklyReport();

  return (
    <section aria-labelledby="activity-heading">
      <h1 id="activity-heading">Activity Overview</h1>

      <div role="tablist" aria-label="Overview sections">
        <button
          role="tab"
          aria-selected={tab === 'activity'}
          onClick={() => setTab('activity')}
        >
          Activity
        </button>
        <button
          role="tab"
          aria-selected={tab === 'browser'}
          onClick={() => setTab('browser')}
        >
          Browser
        </button>
      </div>

      {tab === 'activity' && (
        <>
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
        </>
      )}

      {tab === 'browser' && (
        <>
          {weekly.isLoading && <p role="status">Loading browser data…</p>}
          {weekly.isError && (
            <p role="alert">
              Could not load browser data. Is the backend running on 127.0.0.1:8000?
            </p>
          )}
          {weekly.data?.browser ? (
            <>
              <h2>
                Browsing trends ({weekly.data.start_date} to {weekly.data.end_date})
              </h2>
              <BrowserReportCard browser={weekly.data.browser} />
              <h3>Daily browsing time</h3>
              <ul>
                {weekly.data.browser.daily_totals.map((day) => (
                  <li key={day.date}>
                    {day.date}: {formatDurationMs(day.duration_ms)}
                  </li>
                ))}
              </ul>
            </>
          ) : (
            !weekly.isLoading &&
            !weekly.isError && <p>No browser report available.</p>
          )}
        </>
      )}
    </section>
  );
}

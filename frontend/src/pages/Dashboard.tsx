import { formatDurationMs } from '../api/activity';
import { useTodaySummary } from '../hooks/useActivity';
import { useDailyReport } from '../hooks/useReports';
import { useBehaviorProfile, useFrictionPoints } from '../hooks/useBehavior';
import DailyReportCard from '../components/DailyReportCard';
import FrictionDashboard from '../components/FrictionDashboard';
import FrictionHeatmap from '../components/FrictionHeatmap';
import ObservationProgress from '../components/ObservationProgress';

export default function Dashboard() {
  const { data, isLoading, isError } = useTodaySummary();
  const report = useDailyReport();
  const profile = useBehaviorProfile();
  const friction = useFrictionPoints();
  const topApp = data?.top_apps[0];

  return (
    <section aria-labelledby="dashboard-heading">
      <h1 id="dashboard-heading">Dashboard</h1>
      <p>Observation mode - all data stays local.</p>

      <ObservationProgress />

      {isLoading && <p role="status">Loading activity data…</p>}
      {isError && (
        <p role="alert">
          Could not load activity data. Is the backend running on 127.0.0.1:8000?
        </p>
      )}

      {data && (
        <div className="stats">
          <div>
            <span>Total time today</span>
            <strong>{formatDurationMs(data.total_duration_ms)}</strong>
          </div>
          <div>
            <span>Top application</span>
            <strong>{topApp ? topApp.app : 'None recorded yet'}</strong>
          </div>
        </div>
      )}

      <h2>Daily report</h2>
      {report.isLoading && <p role="status">Loading daily report…</p>}
      {report.isError && <p role="alert">Could not load the daily report.</p>}
      {report.data && report.data.total_duration_ms > 0 && (
        <DailyReportCard report={report.data} />
      )}
      {report.data && report.data.total_duration_ms === 0 && (
        <p>No activity recorded yet today.</p>
      )}

      <h2>Friction</h2>
      {(profile.isLoading || friction.isLoading) && (
        <p role="status">Loading friction data…</p>
      )}
      {(profile.isError || friction.isError) && (
        <p role="alert">Could not load friction data.</p>
      )}
      {profile.data && friction.data && !profile.isError && !friction.isError && (
        <>
          <FrictionDashboard
            score={profile.data.friction_score}
            points={friction.data.friction_points}
          />
          <FrictionHeatmap points={friction.data.friction_points} />
        </>
      )}

      <h2>Recommendation preview</h2>
      <p>Recommendations appear here once the observation period completes.</p>
    </section>
  );
}

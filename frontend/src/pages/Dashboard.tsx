import { formatDurationMs } from '../api/activity';
import { Link } from 'react-router-dom';
import { useTodaySummary } from '../hooks/useActivity';
import { useDailyReport } from '../hooks/useReports';
import { useBehaviorProfile, useFrictionPoints } from '../hooks/useBehavior';
import { useTopDomains } from '../hooks/useBrowser';
import { useRecommendations } from '../hooks/useRecommendations';
import DailyReportCard from '../components/DailyReportCard';
import FrictionDashboard from '../components/FrictionDashboard';
import FrictionHeatmap from '../components/FrictionHeatmap';
import ObservationProgress from '../components/ObservationProgress';
import RecommendationCard from '../components/RecommendationCard';

export default function Dashboard() {
  const { data, isLoading, isError } = useTodaySummary();
  const report = useDailyReport();
  const profile = useBehaviorProfile();
  const friction = useFrictionPoints();
  const browserDomains = useTopDomains();
  const recommendations = useRecommendations();
  const topApp = data?.top_apps[0];
  const totalVisits = browserDomains.data
    ? browserDomains.data.domains.reduce((sum, d) => sum + d.visit_count, 0)
    : 0;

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

      <h2>Browser activity</h2>
      {browserDomains.isLoading && <p role="status">Loading browser data…</p>}
      {browserDomains.isError && <p role="alert">Could not load browser data.</p>}
      {browserDomains.data && totalVisits > 0 && (
        <div className="stats">
          <div>
            <span>Top domain (7d)</span>
            <strong data-testid="dashboard-top-domain">
              {browserDomains.data.domains[0]?.domain}
            </strong>
          </div>
          <div>
            <span>Visits (7d)</span>
            <strong>{totalVisits}</strong>
          </div>
        </div>
      )}
      {browserDomains.data && totalVisits === 0 && (
        <p>No browser activity recorded yet.</p>
      )}

      <h2>Recommendation preview</h2>
      {recommendations.isLoading && (
        <p role="status">Loading recommendations…</p>
      )}
      {recommendations.isError && (
        <p role="alert">Could not load recommendations.</p>
      )}
      {recommendations.data &&
        recommendations.data.recommendations.length === 0 && (
          <p>Recommendations appear here once the observation period completes.</p>
        )}
      {recommendations.data &&
        recommendations.data.recommendations.length > 0 && (
          <>
            <p>
              <Link to="/recommendations">
                View all ({recommendations.data.recommendations.length})
              </Link>
            </p>
            <ul
              aria-label="Latest recommendations"
              style={{ listStyle: 'none', padding: 0 }}
            >
              {recommendations.data.recommendations.slice(0, 3).map((rec) => (
                <li key={rec.id}>
                  <RecommendationCard recommendation={rec} />
                </li>
              ))}
            </ul>
          </>
        )}
    </section>
  );
}

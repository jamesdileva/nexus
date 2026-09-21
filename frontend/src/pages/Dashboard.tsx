import { formatDurationMs, type AppBreakdownEntry, type AppUsage } from '../api/activity';
import { Link } from 'react-router-dom';
import { useTodaySummary } from '../hooks/useActivity';
import { useDailyReport } from '../hooks/useReports';
import {
  useBehaviorProfile,
  useFrictionPoints,
  useWorkflows,
} from '../hooks/useBehavior';
import { useTopDomains } from '../hooks/useBrowser';
import { useRecommendations } from '../hooks/useRecommendations';
import BrowserSummary from '../components/BrowserSummary';
import CollapsibleSection from '../components/CollapsibleSection';
import DailyReportCard from '../components/DailyReportCard';
import FrictionDashboard from '../components/FrictionDashboard';
import FrictionHeatmap from '../components/FrictionHeatmap';
import ObservationProgress from '../components/ObservationProgress';
import RecommendationPreview from '../components/RecommendationPreview';
import TimeUsageChart from '../components/TimeUsageChart';
import WorkflowSummary from '../components/WorkflowSummary';

function todayChartEntries(topApps: AppUsage[]): AppBreakdownEntry[] {
  const total = topApps.reduce((sum, app) => sum + app.duration_ms, 0);
  return topApps.map((app) => ({
    application: app.app,
    category: null,
    total_ms: app.duration_ms,
    percentage: total > 0 ? (app.duration_ms / total) * 100 : 0,
  }));
}

export default function Dashboard() {
  const { data, isLoading, isError } = useTodaySummary();
  const report = useDailyReport();
  const profile = useBehaviorProfile();
  const friction = useFrictionPoints();
  const workflows = useWorkflows();
  const browserDomains = useTopDomains();
  const recommendations = useRecommendations('new', 3);
  const topApp = data?.top_apps?.[0];

  return (
    <section aria-labelledby="dashboard-heading">
      <h1 id="dashboard-heading">Dashboard</h1>
      <p>Observation mode - all data stays local.</p>

      <ObservationProgress />

      <CollapsibleSection title="Time usage" sectionId="time-usage">
      <p data-testid="today-boundary-note">
        Day boundary is UTC midnight; the counter resets daily while history is
        kept.
      </p>
      {isLoading && <p role="status">Loading activity data…</p>}
      {isError && (
        <p role="alert">
          Could not load activity data. Is the backend running on 127.0.0.1:8000?
        </p>
      )}

      {data && !isError && (
        <>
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
          {(data.top_apps?.length ?? 0) > 0 && (
            <TimeUsageChart
              data={todayChartEntries(data.top_apps)}
              showPercentages
            />
          )}
        </>
      )}
      </CollapsibleSection>

      <CollapsibleSection title="Workflows" sectionId="workflows">
      {workflows.isLoading && <p role="status">Loading workflows…</p>}
      {workflows.isError && <p role="alert">Could not load workflows.</p>}
      {workflows.data && !workflows.isError && (
        <WorkflowSummary workflows={workflows.data.workflows} />
      )}
      </CollapsibleSection>

      <CollapsibleSection title="Daily report" sectionId="daily-report">
      {report.isLoading && <p role="status">Loading daily report…</p>}
      {report.isError && <p role="alert">Could not load the daily report.</p>}
      {report.data && report.data.total_duration_ms > 0 && (
        <DailyReportCard report={report.data} />
      )}
      {report.data && report.data.total_duration_ms === 0 && (
        <p>No activity recorded yet today.</p>
      )}
      </CollapsibleSection>

      <CollapsibleSection title="Friction" sectionId="friction">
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
      </CollapsibleSection>

      <CollapsibleSection title="Browser activity" sectionId="browser-activity">
      {browserDomains.isLoading && <p role="status">Loading browser data…</p>}
      {browserDomains.isError && <p role="alert">Could not load browser data.</p>}
      {browserDomains.data && !browserDomains.isError && (
        <BrowserSummary domains={browserDomains.data.domains} />
      )}
      </CollapsibleSection>

      <CollapsibleSection
        title="Recommendation preview"
        sectionId="recommendation-preview"
      >
      {recommendations.isLoading && (
        <p role="status">Loading recommendations…</p>
      )}
      {recommendations.isError && (
        <p role="alert">Could not load recommendations.</p>
      )}
      {recommendations.data && !recommendations.isError && (
        <RecommendationPreview
          recommendations={recommendations.data.recommendations}
          totalNew={recommendations.data.total_new}
        />
      )}
      </CollapsibleSection>

      <p>
        <Link to="/settings">Settings</Link>
      </p>
    </section>
  );
}

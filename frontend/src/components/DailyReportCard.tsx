import { formatDurationMs, type AppUsage } from '../api/activity';
import type { DailyReport } from '../api/reports';

interface DailyReportCardProps {
  report: DailyReport;
}

function peakHoursLabel(report: DailyReport): string {
  if (report.peak_hours.length === 0) {
    return 'None recorded';
  }
  return report.peak_hours
    .map((peak) => `${String(peak.hour).padStart(2, '0')}:00`)
    .join(', ');
}

function topAppsList(apps: AppUsage[]) {
  if (apps.length === 0) {
    return <p>No applications recorded.</p>;
  }
  return (
    <ul>
      {apps.map((usage) => (
        <li key={usage.app}>
          {usage.app} - {formatDurationMs(usage.duration_ms)}
        </li>
      ))}
    </ul>
  );
}

export default function DailyReportCard({ report }: DailyReportCardProps) {
  return (
    <article aria-label={`Daily report for ${report.date}`}>
      <h3>{report.date}</h3>
      <div className="stats">
        <div>
          <span>Total time</span>
          <strong>{formatDurationMs(report.total_duration_ms)}</strong>
        </div>
        <div>
          <span>Sessions</span>
          <strong>{report.session_count}</strong>
        </div>
        <div>
          <span>App switches</span>
          <strong>{report.app_switches}</strong>
        </div>
        <div>
          <span>Peak hours</span>
          <strong>{peakHoursLabel(report)}</strong>
        </div>
      </div>
      <h4>Top applications</h4>
      {topAppsList(report.top_apps)}
    </article>
  );
}

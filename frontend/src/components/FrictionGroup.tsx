import type { FrictionSignal, Severity } from '../api/behavior';
import CollapsibleSection from './CollapsibleSection';
import FrictionPoint from './FrictionPoint';

const SEVERITY_RANK: Record<string, number> = { high: 3, medium: 2, low: 1 };

export interface FrictionTypeGroup {
  type: string;
  points: FrictionSignal[];
  topSeverity: Severity;
  totalCount: number;
}

export function formatFrictionType(type: string): string {
  const words = type.replace(/_/g, ' ');
  return words.charAt(0).toUpperCase() + words.slice(1);
}

function topSeverityOf(points: FrictionSignal[]): Severity {
  let top: Severity = points[0].severity;
  for (const point of points) {
    if ((SEVERITY_RANK[point.severity] ?? 0) > (SEVERITY_RANK[top] ?? 0)) {
      top = point.severity;
    }
  }
  return top;
}

/** Collapse per-hour/per-pair signals into per-type groups, worst first. */
export function groupFriction(points: FrictionSignal[]): FrictionTypeGroup[] {
  const byType = new Map<string, FrictionSignal[]>();
  for (const point of points) {
    const list = byType.get(point.type) ?? [];
    list.push(point);
    byType.set(point.type, list);
  }
  return [...byType.entries()]
    .map(([type, list]) => ({
      type,
      points: [...list].sort((a, b) => b.count - a.count),
      topSeverity: topSeverityOf(list),
      totalCount: list.reduce((sum, point) => sum + point.count, 0),
    }))
    .sort(
      (a, b) =>
        (SEVERITY_RANK[b.topSeverity] ?? 0) -
          (SEVERITY_RANK[a.topSeverity] ?? 0) ||
        b.points.length - a.points.length,
    );
}

export default function FrictionGroup({ group }: { group: FrictionTypeGroup }) {
  return (
    <CollapsibleSection
      title={`${formatFrictionType(group.type)} ×${group.points.length} · ${group.topSeverity}`}
      sectionId={`friction-${group.type}`}
      defaultOpen={false}
    >
      <ul aria-label={`${formatFrictionType(group.type)} signals`}>
        {group.points.map((point) => (
          <FrictionPoint
            key={`${point.type}:${point.context}`}
            point={point}
          />
        ))}
      </ul>
    </CollapsibleSection>
  );
}

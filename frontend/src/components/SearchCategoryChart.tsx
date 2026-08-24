import type { SearchCategoryCount } from '../api/browser';

const PALETTE = ['#4e79a7', '#f28e2b', '#59a14f', '#e15759', '#b07aa1', '#76b7b2', '#edc948'];

interface SearchCategoryChartProps {
  categories: SearchCategoryCount[];
}

export default function SearchCategoryChart({ categories }: SearchCategoryChartProps) {
  if (categories.length === 0) {
    return <p>No search activity recorded for this period.</p>;
  }
  const sorted = [...categories].sort((a, b) => b.count - a.count);
  const total = sorted.reduce((sum, entry) => sum + entry.count, 0) || 1;
  let start = 0;
  const segments = sorted.map((entry, index) => {
    const sweep = (entry.count / total) * 360;
    const segment = {
      ...entry,
      color: PALETTE[index % PALETTE.length],
      percent: Math.round((entry.count / total) * 100),
      gradientStop: `${start}deg ${(start + sweep).toFixed(1)}deg`,
    };
    start += sweep;
    return segment;
  });
  return (
    <div data-testid="search-category-chart">
      <div
        aria-hidden="true"
        className="pie"
        style={{
          background: `conic-gradient(${segments
            .map((s) => `${s.color} ${s.gradientStop}`)
            .join(', ')})`,
        }}
      />
      <ul aria-label="Search categories" className="chart-legend">
        {segments.map((segment) => (
          <li key={segment.category}>
            <span className="swatch" style={{ backgroundColor: segment.color }} />
            {segment.category} — {segment.count} ({segment.percent}%)
          </li>
        ))}
      </ul>
    </div>
  );
}

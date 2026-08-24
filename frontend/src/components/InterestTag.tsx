import type { CSSProperties } from 'react';

const TAG_COLORS: Record<string, string> = {
  Development: '#2563eb',
  Finance: '#059669',
  Communication: '#d97706',
  Entertainment: '#db2777',
  Productivity: '#7c3aed',
  Social: '#dc2626',
  Shopping: '#ca8a04',
  News: '#0d9488',
  Education: '#4f46e5',
};

const DEFAULT_COLOR = '#64748b';

export function interestColor(name: string): string {
  return TAG_COLORS[name] ?? DEFAULT_COLOR;
}

export default function InterestTag({
  name,
  confidence,
}: {
  name: string;
  confidence?: number;
}) {
  const style: CSSProperties = {
    backgroundColor: interestColor(name),
    borderRadius: '9999px',
    color: '#ffffff',
    fontSize: '0.875rem',
    padding: '0.25rem 0.75rem',
  };
  return (
    <span className="interest-tag" style={style}>
      {name}
      {confidence !== undefined && (
        <span className="interest-confidence">
          {' '}
          {Math.round(confidence * 100)}%
        </span>
      )}
    </span>
  );
}

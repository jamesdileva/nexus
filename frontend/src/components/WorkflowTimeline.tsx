import type { CSSProperties } from 'react';

const STEP_STYLE: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '0.25rem',
};

const ICON_STYLE: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '1.5rem',
  height: '1.5rem',
  borderRadius: '0.25rem',
  backgroundColor: '#2563eb',
  color: '#ffffff',
  fontSize: '0.75rem',
  fontWeight: 700,
};

function iconLabel(app: string): string {
  return app.charAt(0).toUpperCase();
}

export default function WorkflowTimeline({ sequence }: { sequence: string[] }) {
  return (
    <ol
      className="workflow-timeline"
      data-testid="workflow-timeline"
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'center',
        gap: '0.5rem',
        listStyle: 'none',
        padding: 0,
        margin: 0,
      }}
    >
      {sequence.map((app, index) => (
        <li key={`${app}-${index}`} style={STEP_STYLE}>
          {index > 0 && (
            <span aria-hidden="true" style={{ color: '#64748b' }}>
              →
            </span>
          )}
          <span aria-hidden="true" style={ICON_STYLE}>
            {iconLabel(app)}
          </span>
          <span aria-label={`Step ${index + 1}: ${app}`}>{app}</span>
        </li>
      ))}
    </ol>
  );
}

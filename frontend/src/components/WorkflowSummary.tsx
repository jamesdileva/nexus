import type { Workflow } from '../api/behavior';
import WorkflowCard from './WorkflowCard';

interface WorkflowSummaryProps {
  workflows: Workflow[];
}

export default function WorkflowSummary({ workflows }: WorkflowSummaryProps) {
  if (workflows.length === 0) {
    return <p>No workflows detected yet.</p>;
  }
  const sorted = [...workflows].sort((a, b) => b.frequency - a.frequency);
  return (
    <ul aria-label="Workflow summary" style={{ listStyle: 'none', padding: 0 }}>
      {sorted.map((workflow) => (
        <li key={workflow.id}>
          <WorkflowCard workflow={workflow} />
        </li>
      ))}
    </ul>
  );
}

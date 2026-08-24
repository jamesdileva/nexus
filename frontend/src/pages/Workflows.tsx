import WorkflowCard from '../components/WorkflowCard';
import { useWorkflows } from '../hooks/useBehavior';

export default function Workflows() {
  const workflows = useWorkflows();

  return (
    <section aria-labelledby="workflows-heading">
      <h1 id="workflows-heading">Workflows</h1>

      {workflows.isLoading && <p role="status">Loading workflows…</p>}
      {workflows.isError && (
        <p role="alert">
          Could not load workflow patterns. Is the backend running on
          127.0.0.1:8000?
        </p>
      )}

      {workflows.data &&
        (workflows.data.workflows.length === 0 ? (
          <p>No workflows detected yet.</p>
        ) : (
          <ul aria-label="Detected workflows" style={{ listStyle: 'none', padding: 0 }}>
            {workflows.data.workflows.map((workflow) => (
              <li key={workflow.id}>
                <WorkflowCard workflow={workflow} />
              </li>
            ))}
          </ul>
        ))}
    </section>
  );
}

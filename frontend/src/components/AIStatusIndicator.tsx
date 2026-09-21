import { useAiStatus } from '../hooks/useAi';

export default function AIStatusIndicator() {
  const status = useAiStatus();

  if (status.isLoading) {
    return <p role="status">Checking AI status…</p>;
  }
  if (status.isError || !status.data) {
    return <p role="alert">AI status unavailable.</p>;
  }

  const { enabled, available, model } = status.data;
  if (!enabled) {
    return (
      <div data-testid="ai-status" aria-label="AI status">
        <span style={{ color: '#64748b' }}>●</span> AI disabled
      </div>
    );
  }
  return (
    <div data-testid="ai-status" aria-label="AI status">
      <span
        data-testid="ai-status-dot"
        style={{ color: available ? '#16a34a' : '#dc2626' }}
      >
        ●
      </span>{' '}
      {available ? `Local AI ready (${model})` : 'Ollama offline'}
    </div>
  );
}

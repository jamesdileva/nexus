import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Link } from 'react-router-dom';
import { ActivityProvider } from './contexts/ActivityContext';
import { BehaviorProvider } from './contexts/BehaviorContext';
import { BrowserProvider } from './contexts/BrowserContext';
import { RecommendationProvider } from './contexts/RecommendationContext';
import { useBackendHealth } from './hooks/useBackendHealth';
import AppRoutes from './routes';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 10_000,
    },
  },
});

function App() {
  const { ready, waiting } = useBackendHealth();

  if (!ready && waiting) {
    return (
      <div role="status">
        <p>Connecting to the local Nexus service…</p>
      </div>
    );
  }

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserProvider>
        <BehaviorProvider>
          <ActivityProvider>
            <RecommendationProvider>
              <BrowserRouter>
                <nav>
                  <Link to="/">Dashboard</Link>
                  {' | '}
                  <Link to="/activity">Activity</Link>
                  {' | '}
                  <Link to="/browser">Browser</Link>
                  {' | '}
                  <Link to="/insights">Insights</Link>
                  {' | '}
                  <Link to="/recommendations">Recommendations</Link>
                  {' | '}
                  <Link to="/feedback">Feedback</Link>
                  {' | '}
                  <Link to="/workflows">Workflows</Link>
                  {' | '}
                  <Link to="/onboarding">Onboarding</Link>
                  {' | '}
                  <Link to="/settings">Settings</Link>
                </nav>
                <AppRoutes />
              </BrowserRouter>
            </RecommendationProvider>
          </ActivityProvider>
        </BehaviorProvider>
      </BrowserProvider>
    </QueryClientProvider>
  );
}

export default App;

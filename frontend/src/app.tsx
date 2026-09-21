import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, NavLink } from 'react-router-dom';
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
                  <NavLink to="/">Dashboard</NavLink>
                  {' | '}
                  <NavLink to="/activity">Activity</NavLink>
                  {' | '}
                  <NavLink to="/browser">Browser</NavLink>
                  {' | '}
                  <NavLink to="/insights">Insights</NavLink>
                  {' | '}
                  <NavLink to="/recommendations">Recommendations</NavLink>
                  {' | '}
                  <NavLink to="/feedback">Feedback</NavLink>
                  {' | '}
                  <NavLink to="/workflows">Workflows</NavLink>
                  {' | '}
                  <NavLink to="/onboarding">Onboarding</NavLink>
                  {' | '}
                  <NavLink to="/settings">Settings</NavLink>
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

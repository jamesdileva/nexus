import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Link } from 'react-router-dom';
import { ActivityProvider } from './contexts/ActivityContext';
import { BehaviorProvider } from './contexts/BehaviorContext';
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
  return (
    <QueryClientProvider client={queryClient}>
      <BehaviorProvider>
        <ActivityProvider>
          <BrowserRouter>
            <nav>
              <Link to="/">Dashboard</Link>
              {' | '}
              <Link to="/activity">Activity</Link>
              {' | '}
              <Link to="/insights">Insights</Link>
              {' | '}
              <Link to="/onboarding">Onboarding</Link>
            </nav>
            <AppRoutes />
          </BrowserRouter>
        </ActivityProvider>
      </BehaviorProvider>
    </QueryClientProvider>
  );
}

export default App;

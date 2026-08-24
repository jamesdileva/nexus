import { Route, Routes } from 'react-router-dom';
import ActivityOverview from '../pages/ActivityOverview';
import BrowserIntelligence from '../pages/BrowserIntelligence';
import Dashboard from '../pages/Dashboard';
import FeedbackHistory from '../components/FeedbackHistory';
import Insights from '../pages/Insights';
import Onboarding from '../pages/Onboarding';
import Recommendations from '../pages/Recommendations';
import Settings from '../pages/Settings';
import Workflows from '../pages/Workflows';

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Dashboard />} />
      <Route path="/activity" element={<ActivityOverview />} />
      <Route path="/browser" element={<BrowserIntelligence />} />
      <Route path="/feedback" element={<FeedbackHistory />} />
      <Route path="/insights" element={<Insights />} />
      <Route path="/onboarding" element={<Onboarding />} />
      <Route path="/recommendations" element={<Recommendations />} />
      <Route path="/settings" element={<Settings />} />
      <Route path="/workflows" element={<Workflows />} />
    </Routes>
  );
}

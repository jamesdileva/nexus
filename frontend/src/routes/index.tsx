import { Route, Routes } from 'react-router-dom';
import ActivityOverview from '../pages/ActivityOverview';
import Dashboard from '../pages/Dashboard';
import Insights from '../pages/Insights';
import Onboarding from '../pages/Onboarding';

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Dashboard />} />
      <Route path="/activity" element={<ActivityOverview />} />
      <Route path="/insights" element={<Insights />} />
      <Route path="/onboarding" element={<Onboarding />} />
    </Routes>
  );
}

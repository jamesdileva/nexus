import { Route, Routes } from 'react-router-dom';
import ActivityOverview from '../pages/ActivityOverview';
import Dashboard from '../pages/Dashboard';

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Dashboard />} />
      <Route path="/activity" element={<ActivityOverview />} />
    </Routes>
  );
}

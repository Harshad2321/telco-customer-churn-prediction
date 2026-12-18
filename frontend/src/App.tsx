import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ToastProvider } from './components/Toast';
import { AppLayout } from './layouts/AppLayout';
import { OverviewPage } from './pages/OverviewPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { PredictPage } from './pages/PredictPage';
import { BatchPage } from './pages/BatchPage';
import { CustomersPage } from './pages/CustomersPage';
import { SimulatorPage } from './pages/SimulatorPage';
import { ModelsPage } from './pages/ModelsPage';
import { InsightsPage } from './pages/InsightsPage';

export default function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <AppLayout>
          <Routes>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/predict" element={<PredictPage />} />
            <Route path="/batch" element={<BatchPage />} />
            <Route path="/customers" element={<CustomersPage />} />
            <Route path="/simulator" element={<SimulatorPage />} />
            <Route path="/models" element={<ModelsPage />} />
            <Route path="/insights" element={<InsightsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AppLayout>
      </BrowserRouter>
    </ToastProvider>
  );
}

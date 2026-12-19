import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { AppShell } from './components/AppShell';
import { LandingPage } from './pages/LandingPage';
import { AuthPage } from './pages/AuthPage';
import { DashboardPage } from './pages/DashboardPage';
import { ExplorerPage } from './pages/ExplorerPage';
import { DataManagementPage } from './pages/DataManagementPage';
import { NLPExtractorPage } from './pages/NLPExtractorPage';
import { ForecastingPage } from './pages/ForecastingPage';
import { SkillGapPage } from './pages/SkillGapPage';
import { IndiaMapPage } from './pages/IndiaMapPage';
import { AlertsPage } from './pages/AlertsPage';
import { TrainingRecommendationsPage } from './pages/TrainingRecommendationsPage';
import { CapacityOptimizerPage } from './pages/CapacityOptimizerPage';
import { ExplainableAIPage } from './pages/ExplainableAIPage';
import { DocumentOCRPage } from './pages/DocumentOCRPage';
import { AssistantPage } from './pages/AssistantPage';
import { ReportsPage } from './pages/ReportsPage';
import { AdminPage } from './pages/AdminPage';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/auth" element={<AuthPage />} />
          <Route element={<AppShell />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/explorer" element={<ExplorerPage />} />
            <Route path="/data-management" element={<DataManagementPage />} />
            <Route path="/nlp-extractor" element={<NLPExtractorPage />} />
            <Route path="/forecasting" element={<ForecastingPage />} />
            <Route path="/skill-gap" element={<SkillGapPage />} />
            <Route path="/india-map" element={<IndiaMapPage />} />
            <Route path="/alerts" element={<AlertsPage />} />
            <Route path="/training-recommendations" element={<TrainingRecommendationsPage />} />
            <Route path="/capacity-optimizer" element={<CapacityOptimizerPage />} />
            <Route path="/explainable-ai" element={<ExplainableAIPage />} />
            <Route path="/document-ocr" element={<DocumentOCRPage />} />
            <Route path="/assistant" element={<AssistantPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/admin" element={<AdminPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;

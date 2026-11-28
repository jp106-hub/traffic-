import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './contexts/AuthContext';
import { ThemeProvider } from './contexts/ThemeContext';
import { useAuth } from './hooks/useAuth';
import { MainLayout } from './components/layout/MainLayout';
import { LoadingSpinner } from './components/common/LoadingSpinner';

// Pages
import { LoginPage } from './pages/auth/LoginPage';
import { RegisterPage } from './pages/auth/RegisterPage';
import { Dashboard } from './pages/Dashboard';
import { TrafficPage } from './pages/TrafficPage';
import { EnvironmentPage } from './pages/EnvironmentPage';
import { WeatherPage } from './pages/WeatherPage';
import { EmergencyPage } from './pages/EmergencyPage';
import { ElectricityPage } from './pages/ElectricityPage';
import { WaterPage } from './pages/WaterPage';
import { WastePage } from './pages/WastePage';
import { PredictionsPage } from './pages/PredictionsPage';
import { CityMapPage } from './pages/CityMapPage';
import { SensorsPage } from './pages/SensorsPage';
import { AIAssistantPage } from './pages/AIAssistantPage';
import { ReportsPage } from './pages/ReportsPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { UserManagementPage } from './pages/UserManagementPage';
import { SettingsPage } from './pages/SettingsPage';

// Protected Route Guard
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-gray-950">
        <LoadingSpinner size="lg" message="Verifying security credentials..." />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
};

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Routes */}
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            {/* Protected Routes inside MainLayout */}
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <MainLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="/dashboard" replace />} />
              <Route path="dashboard" element={<Dashboard />} />
              <Route path="traffic" element={<TrafficPage />} />
              <Route path="environment" element={<EnvironmentPage />} />
              <Route path="weather" element={<WeatherPage />} />
              <Route path="emergency" element={<EmergencyPage />} />
              <Route path="electricity" element={<ElectricityPage />} />
              <Route path="water" element={<WaterPage />} />
              <Route path="waste" element={<WastePage />} />
              <Route path="predictions" element={<PredictionsPage />} />
              <Route path="map" element={<CityMapPage />} />
              <Route path="sensors" element={<SensorsPage />} />
              <Route path="ai-assistant" element={<AIAssistantPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="notifications" element={<NotificationsPage />} />
              <Route path="users" element={<UserManagementPage />} />
              <Route path="settings" element={<SettingsPage />} />
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;

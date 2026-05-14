import React, { useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import useThemeStore from './store/themeStore';
import useAuthStore from './store/authStore';

// Layouts
import AppLayout from './components/layout/AppLayout';

// Components
import ProtectedRoute from './components/auth/ProtectedRoute';

// Pages
import LoginPage from './pages/auth/LoginPage';
import SignupPage from './pages/auth/SignupPage';
import ForgotPasswordPage from './pages/auth/ForgotPasswordPage';
import ResetPasswordPage from './pages/auth/ResetPasswordPage';
import DashboardPage from './pages/dashboard/DashboardPage';
import EmployeeListPage from './pages/employees/EmployeeListPage';
import DepartmentListPage from './pages/departments/DepartmentListPage';
import AttendancePage from './pages/attendance/AttendancePage';
import LeaveRequestPage from './pages/leaves/LeaveRequestPage';
import ChatPage from './pages/chat/ChatPage';
import DocumentListPage from './pages/documents/DocumentListPage';
import ReportsPage from './pages/reports/ReportsPage';
import AttritionDashboardPage from './pages/attrition/AttritionDashboardPage';
import DatasetPage from './pages/attrition/DatasetPage';
import AlertsPage from './pages/attrition/AlertsPage';
import ActivityPage from './pages/activity/ActivityPage';

const App = () => {
  const { isDarkMode } = useThemeStore();
  const { checkAuth } = useAuthStore();

  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDarkMode]);

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  return (
    <Router>
      <div className="min-h-screen transition-colors duration-300">
        <Routes>
          {/* Public Routes */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/reset-password/:token" element={<ResetPasswordPage />} />
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          
          {/* Protected Routes */}
          <Route element={<ProtectedRoute />}>
            <Route element={<AppLayout />}>
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/employees" element={<ProtectedRoute allowedRoles={['admin', 'hr']}><EmployeeListPage /></ProtectedRoute>} />
              <Route path="/departments" element={<ProtectedRoute allowedRoles={['admin', 'hr']}><DepartmentListPage /></ProtectedRoute>} />
              <Route path="/attendance" element={<AttendancePage />} />
              <Route path="/leaves" element={<LeaveRequestPage />} />
              <Route path="/chat" element={<ChatPage />} />
              <Route path="/activity" element={<ActivityPage />} />
              <Route path="/documents" element={<DocumentListPage />} />
              <Route path="/reports" element={<ProtectedRoute allowedRoles={['admin', 'hr']}><ReportsPage /></ProtectedRoute>} />
              <Route path="/attrition" element={<ProtectedRoute allowedRoles={['admin', 'hr']}><AttritionDashboardPage /></ProtectedRoute>} />
              <Route path="/attrition/datasets" element={<ProtectedRoute allowedRoles={['admin', 'hr']}><DatasetPage /></ProtectedRoute>} />
              <Route path="/attrition/alerts" element={<ProtectedRoute allowedRoles={['admin', 'hr']}><AlertsPage /></ProtectedRoute>} />
              <Route path="*" element={<div className="flex h-full items-center justify-center text-slate-500">Page under construction</div>} />
            </Route>
          </Route>
        </Routes>
      </div>
    </Router>
  );
};

export default App;

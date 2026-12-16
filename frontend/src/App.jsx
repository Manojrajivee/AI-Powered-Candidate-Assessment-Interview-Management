import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { Layout } from './components/Layout';
import { ProtectedRoute } from './components/ProtectedRoute';
import { PortalLoginPage } from './pages/PortalLoginPage';
import { CandidateDashboardPage } from './pages/CandidateDashboardPage';
import { ProfilePage } from './pages/ProfilePage';
import { McqAssessmentPage } from './pages/McqAssessmentPage';
import { CodingAssessmentPage } from './pages/CodingAssessmentPage';
import { AiInterviewPage } from './pages/AiInterviewPage';
import { VideoInterviewPage } from './pages/VideoInterviewPage';
import { PerformanceReportPage } from './pages/PerformanceReportPage';
import { RecruiterIntegrationPage } from './pages/RecruiterIntegrationPage';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<PortalLoginPage />} />
          <Route path="/invite/:token" element={<PortalLoginPage />} />

          <Route
            path="/dashboard"
            element={
              <ProtectedRoute allowRole="candidate">
                <Layout>
                  <CandidateDashboardPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedRoute allowRole="candidate">
                <Layout>
                  <ProfilePage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessment/mcq"
            element={
              <ProtectedRoute allowRole="candidate">
                <Layout>
                  <McqAssessmentPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessment/coding"
            element={
              <ProtectedRoute allowRole="candidate">
                <Layout>
                  <CodingAssessmentPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessment/ai-interview"
            element={
              <ProtectedRoute allowRole="candidate">
                <Layout>
                  <AiInterviewPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/video-interview"
            element={
              <ProtectedRoute>
                <Layout>
                  <VideoInterviewPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/video-interview/:roomId"
            element={
              <ProtectedRoute>
                <Layout>
                  <VideoInterviewPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/report"
            element={
              <ProtectedRoute allowRole="candidate">
                <Layout>
                  <PerformanceReportPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/recruiter"
            element={
              <ProtectedRoute allowRole="recruiter">
                <Layout>
                  <RecruiterIntegrationPage />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

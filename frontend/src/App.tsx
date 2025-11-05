import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { AuthProvider, useAuth } from './hooks/useAuth'
import LoginView from './components/auth/LoginView'
import MainView from './components/main/MainView'
import ReferenceManagementView from './components/reference/ReferenceManagementView'
import CalibrationView from './components/calibration/CalibrationView'
import SettingsView from './components/settings/SettingsView'
import HistoryView from './components/history/HistoryView'
import DiagnosticsView from './components/diagnostics/DiagnosticsView'
import Header from './components/ui/Header'
import './App.css'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isLoading } = useAuth()

  if (isLoading) {
    return <div className="min-h-screen flex items-center justify-center">Loading...</div>
  }

  // Allow page to render even when not authenticated (no redirect to login)
  // Components can handle logged-out state internally
  return <>{children}</>
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="min-h-screen bg-background">
          <Routes>
            <Route path="/login" element={<LoginView />} />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <Header />
                  <MainView />
                </ProtectedRoute>
              }
            />
            <Route
              path="/references"
              element={
                <ProtectedRoute>
                  <Header />
                  <ReferenceManagementView />
                </ProtectedRoute>
              }
            />
            <Route
              path="/calibration"
              element={
                <ProtectedRoute>
                  <Header />
                  <CalibrationView />
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <Header />
                  <SettingsView />
                </ProtectedRoute>
              }
            />
            <Route
              path="/history"
              element={
                <ProtectedRoute>
                  <Header />
                  <HistoryView />
                </ProtectedRoute>
              }
            />
            <Route
              path="/diagnostics"
              element={
                <ProtectedRoute>
                  <Header />
                  <DiagnosticsView />
                </ProtectedRoute>
              }
            />
          </Routes>
        </div>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App

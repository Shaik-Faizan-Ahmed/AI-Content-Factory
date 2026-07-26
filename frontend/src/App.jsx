import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom"
import { AuthProvider, useAuth } from "./context/AuthContext"

import LandingPage          from "./pages/LandingPage"
import SpikePage            from "./pages/SpikePage"
import LandingExperience    from "./pages/LandingExperience"
import LoginPage            from "./pages/LoginPage"
import SignupPage           from "./pages/SignupPage"
import DashboardPage        from "./pages/DashboardPage"
import GenerateProjectPage  from "./pages/GenerateProjectPage"
import ProjectWorkspacePage from "./pages/ProjectWorkspacePage"
import ProjectsPage         from "./pages/ProjectsPage"
import SettingsPage         from "./pages/SettingsPage"

// Redirect to /login if not authenticated
function ProtectedRoute({ children }) {
    const { user, loading } = useAuth()
    if (loading) return null  // wait while checking localStorage
    if (!user) return <Navigate to="/login" replace />
    return children
}

function AppRoutes() {
    return (
        <Routes>
            {/* Public */}
            <Route path="/"           element={<LandingPage />} />
            <Route path="/spike"      element={<SpikePage />} />
            <Route path="/landing-v2" element={<LandingExperience />} />
            <Route path="/login"      element={<LoginPage />} />
            <Route path="/signup" element={<SignupPage />} />

            {/* Protected */}
            <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/generate"  element={<ProtectedRoute><GenerateProjectPage /></ProtectedRoute>} />
            <Route path="/projects"  element={<ProtectedRoute><ProjectsPage /></ProtectedRoute>} />
            <Route path="/projects/:id" element={<ProtectedRoute><ProjectWorkspacePage /></ProtectedRoute>} />
            <Route path="/settings"  element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />
        </Routes>
    )
}

function App() {
    return (
        <AuthProvider>
            <BrowserRouter>
                <AppRoutes />
            </BrowserRouter>
        </AuthProvider>
    )
}

export default App

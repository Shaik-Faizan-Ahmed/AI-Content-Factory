import { BrowserRouter, Routes, Route, Navigate, Outlet } from "react-router-dom"
import { AuthProvider, useAuth } from "./context/AuthContext"
import { ProjectConfigProvider } from "./context/ProjectConfigContext"

import LandingPage               from "./pages/LandingPage"
import LoginPage                 from "./pages/LoginPage"
import SignupPage                from "./pages/SignupPage"
import DashboardPage             from "./pages/DashboardPage"
import GenerateProjectPage       from "./pages/GenerateProjectPage"
import GenerateVideoSettingsPage    from "./pages/GenerateVideoSettingsPage"
import GeneratePodcastSettingsPage  from "./pages/GeneratePodcastSettingsPage"
import GenerateBlogSettingsPage     from "./pages/GenerateBlogSettingsPage"
import ProjectWorkspacePage      from "./pages/ProjectWorkspacePage"
import ProjectDetailsPage        from "./pages/ProjectDetailsPage"
import ProjectsPage              from "./pages/ProjectsPage"
import SettingsPage              from "./pages/SettingsPage"
import BrandProfilePage          from "./pages/BrandProfilePage"
import CalendarPage              from "./pages/CalendarPage"
import { BrandProfileProvider } from "./context/BrandProfileContext"

function ProtectedRoute({ children }) {
    const { user, loading } = useAuth()
    if (loading) return null
    if (!user) return <Navigate to="/login" replace />
    return children
}

// Wraps the whole /generate flow in one ProjectConfigProvider instance so
// shared state and per-format configuration survive navigation between pages.
function GenerateFlowLayout() {
    return (
        <ProtectedRoute>
            <ProjectConfigProvider>
                <Outlet />
            </ProjectConfigProvider>
        </ProtectedRoute>
    )
}

function AppRoutes() {
    return (
        <Routes>
            <Route path="/"        element={<LandingPage />} />
            <Route path="/login"   element={<LoginPage />} />
            <Route path="/signup"  element={<SignupPage />} />

            <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />

            {/* Generate flow — shares config state via ProjectConfigProvider */}
            <Route path="/generate" element={<GenerateFlowLayout />}>
                <Route index  element={<GenerateProjectPage />} />
                <Route path="video"   element={<GenerateVideoSettingsPage />} />
                <Route path="podcast" element={<GeneratePodcastSettingsPage />} />
                <Route path="blog" element={<GenerateBlogSettingsPage />} />
            </Route>

            <Route path="/projects"  element={<ProtectedRoute><ProjectsPage /></ProtectedRoute>} />
            <Route path="/calendar" element={<ProtectedRoute><CalendarPage /></ProtectedRoute>} />

            {/* Page 1 — active workspace (temporary) */}
            <Route path="/projects/:id/workspace" element={<ProtectedRoute><ProjectWorkspacePage /></ProtectedRoute>} />

            {/* Page 2 — project details (permanent home) */}
            <Route path="/projects/:id" element={<ProtectedRoute><ProjectDetailsPage /></ProtectedRoute>} />

            <Route path="/settings" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />
            <Route path="/brand-profile" element={<ProtectedRoute><BrandProfilePage /></ProtectedRoute>} />
        </Routes>
    )
}

function App() {
    return (
        <AuthProvider>
            <BrowserRouter>
                <BrandProfileProvider>
                    <AppRoutes />
                </BrandProfileProvider>
            </BrowserRouter>
        </AuthProvider>
    )
}

export default App

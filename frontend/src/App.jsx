import { Link, Navigate, Route, Routes } from 'react-router-dom'
import VerifyEmailBanner from './components/VerifyEmailBanner.jsx'
import { useAuth } from './context/AuthContext.jsx'
import LoginPage from './pages/LoginPage.jsx'
import ForgotPasswordPage from './pages/ForgotPasswordPage.jsx'
import ResetPasswordPage from './pages/ResetPasswordPage.jsx'
import VerifyEmailPage from './pages/VerifyEmailPage.jsx'
import SessionsPage from './pages/SessionsPage.jsx'
import RecipeListPage from './pages/RecipeListPage.jsx'
import RecipeDetailPage from './pages/RecipeDetailPage.jsx'
import Footer from './Footer.jsx'

function PrivateRoute({ children }) {
  const { isAuthenticated } = useAuth()
  return isAuthenticated ? children : <Navigate to="/login" replace />
}

export default function App() {
  const { isAuthenticated, userEmail, logout } = useAuth()

  return (
    <div className="app">
      <header className="topbar">
        <Link to="/" className="brand">
          Recetario
        </Link>
        <nav>
          {isAuthenticated ? (
            <>
              <span className="user-email">{userEmail}</span>
              <Link to="/sessions">Sesiones</Link>
              <button onClick={logout}>Salir</button>
            </>
          ) : (
            <Link to="/login">Ingresar</Link>
          )}
        </nav>
      </header>

      <VerifyEmailBanner />

      <main>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/verify-email" element={<VerifyEmailPage />} />
          <Route
            path="/sessions"
            element={
              <PrivateRoute>
                <SessionsPage />
              </PrivateRoute>
            }
          />
          <Route path="/" element={<RecipeListPage />} />
          <Route
            path="/recipes/new"
            element={
              <PrivateRoute>
                <RecipeDetailPage mode="new" />
              </PrivateRoute>
            }
          />
          <Route path="/recipes/:id" element={<RecipeDetailPage mode="view" />} />
        </Routes>
      </main>

      <Footer />
    </div>
  )
}

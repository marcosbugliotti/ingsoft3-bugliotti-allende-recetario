import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api.js'
import AuthVisualAside from '../components/AuthVisualAside.jsx'

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token') || ''
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const canSubmit = token && password.trim().length >= 8

  async function handleSubmit(e) {
    e.preventDefault()
    if (!canSubmit) return
    setError('')
    setLoading(true)
    try {
      await api.resetPassword(token, password)
      navigate('/login')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-shell">
      <AuthVisualAside />

      <div className="auth-card">
        <h1 className="auth-title">Elegir contraseña nueva</h1>
        {!token ? (
          <>
            <p className="auth-subtitle">
              Este enlace no es válido. Pedí uno nuevo desde "Olvidé mi contraseña".
            </p>
            <p className="auth-switch">
              <Link to="/forgot-password" className="btn-link">
                Pedir un link nuevo
              </Link>
            </p>
          </>
        ) : (
          <>
            <p className="auth-subtitle">Elegí una contraseña nueva de al menos 8 caracteres.</p>
            <form className="auth-form" onSubmit={handleSubmit}>
              <div className="form-row">
                <label htmlFor="password">Contraseña nueva</label>
                <input
                  id="password"
                  type="password"
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>
              {error && (
                <p className="error" role="alert">
                  {error}
                </p>
              )}
              <button type="submit" className="btn-primary auth-submit" disabled={!canSubmit || loading}>
                {loading ? 'Guardando...' : 'Guardar contraseña'}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  )
}

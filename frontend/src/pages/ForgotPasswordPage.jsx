import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import AuthVisualAside from '../components/AuthVisualAside.jsx'

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [enviado, setEnviado] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    if (!email.trim()) return
    setError('')
    setLoading(true)
    try {
      await api.forgotPassword(email)
      setEnviado(true)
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
        <h1 className="auth-title">Olvidé mi contraseña</h1>
        {enviado ? (
          <>
            <p className="auth-subtitle">
              Si ese email está registrado, te mandamos un link para elegir una contraseña
              nueva. Revisá tu casilla.
            </p>
            <p className="auth-switch">
              <Link to="/login" className="btn-link">
                Volver a ingresar
              </Link>
            </p>
          </>
        ) : (
          <>
            <p className="auth-subtitle">
              Escribí el email con el que te registraste y te mandamos un link para elegir una
              contraseña nueva.
            </p>
            <form className="auth-form" onSubmit={handleSubmit}>
              <div className="form-row">
                <label htmlFor="email">Email</label>
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
              {error && (
                <p className="error" role="alert">
                  {error}
                </p>
              )}
              <button
                type="submit"
                className="btn-primary auth-submit"
                disabled={!email.trim() || loading}
              >
                {loading ? 'Enviando...' : 'Mandar link'}
              </button>
            </form>
            <p className="auth-switch">
              <Link to="/login" className="btn-link">
                Volver a ingresar
              </Link>
            </p>
          </>
        )}
      </div>
    </div>
  )
}

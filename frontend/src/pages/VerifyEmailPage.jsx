import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api.js'
import AuthVisualAside from '../components/AuthVisualAside.jsx'
import { useAuth } from '../context/AuthContext.jsx'

export default function VerifyEmailPage() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token') || ''
  const [estado, setEstado] = useState('cargando') // 'cargando' | 'ok' | 'error'
  const [error, setError] = useState('')
  const { refreshMe } = useAuth()

  useEffect(() => {
    if (!token) {
      setEstado('error')
      setError('Este enlace no es válido.')
      return
    }
    api
      .verifyEmail(token)
      .then(() => {
        setEstado('ok')
        refreshMe()
      })
      .catch((err) => {
        setEstado('error')
        setError(err.message)
      })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  return (
    <div className="auth-shell">
      <AuthVisualAside />

      <div className="auth-card">
        <h1 className="auth-title">Confirmar email</h1>
        {estado === 'cargando' && <p className="auth-subtitle">Confirmando...</p>}
        {estado === 'ok' && (
          <p className="auth-subtitle">Listo, tu email quedó confirmado.</p>
        )}
        {estado === 'error' && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <p className="auth-switch">
          <Link to="/" className="btn-link">
            Ir al inicio
          </Link>
        </p>
      </div>
    </div>
  )
}

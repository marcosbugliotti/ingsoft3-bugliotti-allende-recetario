import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import AuthVisualAside from '../components/AuthVisualAside.jsx'
import { useAuth } from '../context/AuthContext.jsx'

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID

export default function LoginPage() {
  const [mode, setMode] = useState('login') // 'login' | 'register'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()
  const googleButtonRef = useRef(null)

  const canSubmit = email.trim() && password.trim() && (mode === 'login' || name.trim())

  async function handleSubmit(e) {
    e.preventDefault()
    if (!canSubmit) return
    setError('')
    setLoading(true)
    try {
      if (mode === 'register') {
        await api.register({ email, password, name })
      }
      const tokens = await api.login({ email, password })
      login(tokens, email)
      navigate('/')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleGoogleCredential(response) {
    setError('')
    try {
      const tokens = await api.googleLogin(response.credential)
      login(tokens, email || 'tu cuenta de Google')
      navigate('/')
    } catch (err) {
      setError(err.message)
    }
  }

  // Sin client id configurado (todavía no se dio de alta en Google Cloud),
  // el botón simplemente no se muestra: no tiene sentido cargar el script.
  useEffect(() => {
    if (!GOOGLE_CLIENT_ID || !googleButtonRef.current) return

    const script = document.createElement('script')
    script.src = 'https://accounts.google.com/gsi/client'
    script.async = true
    script.onload = () => {
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: handleGoogleCredential,
      })
      window.google.accounts.id.renderButton(googleButtonRef.current, {
        theme: 'outline',
        size: 'large',
        width: 320,
        text: 'continue_with',
        locale: 'es',
      })
    }
    document.body.appendChild(script)

    return () => {
      document.body.removeChild(script)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className="auth-shell">
      <AuthVisualAside />

      <div className="auth-card">
        <h1 className="auth-title">{mode === 'login' ? 'Ingresar' : 'Crear cuenta'}</h1>
        <p className="auth-subtitle">
          {mode === 'login'
            ? 'Entrá para ver y guardar tus recetas.'
            : 'Creá tu cuenta para empezar a guardar recetas.'}
        </p>
        <form className="auth-form" onSubmit={handleSubmit}>
          {mode === 'register' && (
            <div className="form-row">
              <label htmlFor="name">Nombre</label>
              <input
                id="name"
                autoComplete="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
          )}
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
          <div className="form-row">
            <label htmlFor="password">Contraseña</label>
            <input
              id="password"
              type="password"
              autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {mode === 'login' && (
            <Link to="/forgot-password" className="btn-link auth-forgot">
              ¿Olvidaste tu contraseña?
            </Link>
          )}
          <button type="submit" className="btn-primary auth-submit" disabled={!canSubmit || loading}>
            {loading ? 'Cargando...' : mode === 'login' ? 'Ingresar' : 'Registrarme'}
          </button>
        </form>
        {GOOGLE_CLIENT_ID && (
          <div className="auth-divider" role="separator">
            <span>o</span>
          </div>
        )}
        <div ref={googleButtonRef} className="auth-google-button" />
        <p className="auth-switch">
          {mode === 'login' ? (
            <>
              ¿No tenés cuenta?{' '}
              <button type="button" className="btn-link" onClick={() => setMode('register')}>
                Registrate
              </button>
            </>
          ) : (
            <>
              ¿Ya tenés cuenta?{' '}
              <button type="button" className="btn-link" onClick={() => setMode('login')}>
                Ingresá
              </button>
            </>
          )}
        </p>
      </div>
    </div>
  )
}

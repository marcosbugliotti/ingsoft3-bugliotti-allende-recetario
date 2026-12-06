import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../context/AuthContext.jsx'

const VISUAL_POINTS = [
  'Guardá las recetas que querés repetir.',
  'Escalá las porciones sin hacer la cuenta a mano.',
  'Tildá los ingredientes a medida que cocinás.',
]

export default function LoginPage() {
  const [mode, setMode] = useState('login') // 'login' | 'register'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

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
      const { access_token } = await api.login({ email, password })
      login(access_token, email)
      navigate('/')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-shell">
      <aside className="auth-visual" aria-hidden="true">
        <div className="auth-visual-inner">
          <p className="auth-visual-kicker">Recetario</p>
          <h2 className="auth-visual-title">Tu recetario, a la medida de tu mesa.</h2>
          <ul className="auth-visual-points">
            {VISUAL_POINTS.map((point) => (
              <li key={point}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path
                    d="M5 13l4 4L19 7"
                    stroke="currentColor"
                    strokeWidth="2.4"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>
        <svg
          className="auth-visual-mark"
          viewBox="0 0 120 120"
          fill="none"
          aria-hidden="true"
        >
          <circle cx="60" cy="60" r="58" stroke="white" strokeWidth="1.5" />
          <path
            d="M40 30v22c0 6 4 10 8 10"
            stroke="white"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
          <path d="M40 30v60" stroke="white" strokeWidth="1.5" strokeLinecap="round" />
          <path d="M48 30v16" stroke="white" strokeWidth="1.5" strokeLinecap="round" />
          <path
            d="M80 30c-6 0-10 8-10 18s4 14 10 14"
            stroke="white"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
          <path d="M80 30v60" stroke="white" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      </aside>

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
          <button type="submit" className="btn-primary auth-submit" disabled={!canSubmit || loading}>
            {loading ? 'Cargando...' : mode === 'login' ? 'Ingresar' : 'Registrarme'}
          </button>
        </form>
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

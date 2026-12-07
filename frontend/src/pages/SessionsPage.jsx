import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../context/AuthContext.jsx'

function formatearFecha(iso) {
  return new Date(iso).toLocaleString('es-AR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export default function SessionsPage() {
  const { token, refreshToken } = useAuth()
  const [sesiones, setSesiones] = useState(null)
  const [error, setError] = useState('')
  const [revocando, setRevocando] = useState(null)

  async function cargar() {
    setError('')
    try {
      const data = await api.listSessions(refreshToken, token)
      setSesiones(data)
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    cargar()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function handleRevoke(id) {
    setRevocando(id)
    setError('')
    try {
      await api.revokeSession(id, token)
      setSesiones((actuales) => actuales.filter((s) => s.id !== id))
    } catch (err) {
      setError(err.message)
    } finally {
      setRevocando(null)
    }
  }

  return (
    <div className="sessions-page">
      <p className="auth-switch">
        <Link to="/" className="btn-back">
          ← Volver
        </Link>
      </p>
      <div className="list-header">
        <h1>Sesiones activas</h1>
        <p className="list-subtitle">
          Los dispositivos donde iniciaste sesión y todavía no cerraste. Cerrar una la desloguea
          la próxima vez que intente renovar su sesión.
        </p>
      </div>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {sesiones === null && !error && <p className="muted-note">Cargando...</p>}

      {sesiones?.length === 0 && <p className="muted-note">No hay sesiones activas.</p>}

      <ul className="sessions-list">
        {sesiones?.map((sesion) => (
          <li key={sesion.id} className="session-row">
            <div>
              <p className="session-row-title">
                {sesion.is_current ? (
                  <span className="badge public">Este dispositivo</span>
                ) : (
                  'Otro dispositivo'
                )}
              </p>
              <p className="muted-note">
                Iniciada el {formatearFecha(sesion.created_at)} · vence el{' '}
                {formatearFecha(sesion.expires_at)}
              </p>
            </div>
            <button
              type="button"
              className="btn-danger"
              disabled={revocando === sesion.id}
              onClick={() => handleRevoke(sesion.id)}
            >
              {revocando === sesion.id ? 'Cerrando...' : 'Cerrar sesión'}
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}

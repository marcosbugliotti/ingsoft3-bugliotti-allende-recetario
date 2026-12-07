import { useState } from 'react'
import { api } from '../api.js'
import { useAuth } from '../context/AuthContext.jsx'

export default function VerifyEmailBanner() {
  const { isAuthenticated, emailVerified, userEmail } = useAuth()
  const [enviado, setEnviado] = useState(false)
  const [enviando, setEnviando] = useState(false)

  if (!isAuthenticated || emailVerified !== false) return null

  async function handleResend() {
    setEnviando(true)
    try {
      await api.resendVerification(userEmail)
      setEnviado(true)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="verify-banner" role="status">
      <span>Todavía no confirmaste tu email.</span>
      {enviado ? (
        <span>Te mandamos un link, revisá tu casilla.</span>
      ) : (
        <button type="button" className="btn-link" disabled={enviando} onClick={handleResend}>
          {enviando ? 'Enviando...' : 'Reenviar confirmación'}
        </button>
      )}
    </div>
  )
}

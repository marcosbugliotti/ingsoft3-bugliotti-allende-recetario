import { createContext, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { api, setAuthHandlers } from '../api.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem('recetario_token'))
  const [refreshToken, setRefreshToken] = useState(() =>
    localStorage.getItem('recetario_refresh_token'),
  )
  const [userEmail, setUserEmail] = useState(() => localStorage.getItem('recetario_email'))
  const [emailVerified, setEmailVerified] = useState(null) // null: todavía no se sabe

  // api.js vive fuera de React: necesita leer el refresh token vigente en el
  // momento de un 401, no el que había cuando se registró el handler.
  const refreshTokenRef = useRef(refreshToken)
  refreshTokenRef.current = refreshToken
  const tokenRef = useRef(token)
  tokenRef.current = token

  async function refreshMe() {
    if (!tokenRef.current) return
    try {
      const me = await api.me(tokenRef.current)
      setEmailVerified(me.email_verified)
    } catch {
      // Si esto falla, el resto de la app ya se va a enterar (otro 401)
    }
  }

  useEffect(() => {
    if (token) refreshMe()
    else setEmailVerified(null)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  useEffect(() => {
    if (token) localStorage.setItem('recetario_token', token)
    else localStorage.removeItem('recetario_token')
  }, [token])

  useEffect(() => {
    if (refreshToken) localStorage.setItem('recetario_refresh_token', refreshToken)
    else localStorage.removeItem('recetario_refresh_token')
  }, [refreshToken])

  useEffect(() => {
    if (userEmail) localStorage.setItem('recetario_email', userEmail)
    else localStorage.removeItem('recetario_email')
  }, [userEmail])

  useEffect(() => {
    setAuthHandlers({
      getRefreshToken: () => refreshTokenRef.current,
      onTokensRefreshed: (tokens) => {
        setToken(tokens.access_token)
        setRefreshToken(tokens.refresh_token)
      },
      onAuthExpired: () => {
        setToken(null)
        setRefreshToken(null)
      },
    })
  }, [])

  const value = useMemo(
    () => ({
      token,
      refreshToken,
      userEmail,
      emailVerified,
      isAuthenticated: Boolean(token),
      login: (tokens, email) => {
        setToken(tokens.access_token)
        setRefreshToken(tokens.refresh_token)
        setUserEmail(email)
      },
      logout: () => {
        if (refreshTokenRef.current) api.logout(refreshTokenRef.current).catch(() => {})
        setToken(null)
        setRefreshToken(null)
        setUserEmail(null)
      },
      refreshMe,
    }),
    [token, refreshToken, userEmail, emailVerified],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth debe usarse dentro de AuthProvider')
  return ctx
}

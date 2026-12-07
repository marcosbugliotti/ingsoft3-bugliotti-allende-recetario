const BASE_URL = '/api'

// El "detail" de un error de FastAPI es un string (las excepciones que
// lanza nuestro código) o, en un error de validación de Pydantic, una
// lista de {loc, msg, ...} — una por campo inválido.
function mensajeDeError(detail, status) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const campo = item.loc?.at(-1) // último elemento de loc: el nombre del campo
        return campo ? `${campo}: ${item.msg}` : item.msg
      })
      .join(', ')
  }
  return `Error ${status}`
}

// AuthProvider se registra acá una vez montado, para que `request` pueda
// renovar el access token solo cuando vence, sin que cada página tenga que
// saber nada de refresh tokens.
let authHandlers = null
export function setAuthHandlers(handlers) {
  authHandlers = handlers
}

async function fetchOnce(path, method, body, token) {
  const headers = { 'Content-Type': 'application/json' }
  if (token) headers.Authorization = `Bearer ${token}`
  return fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
}

async function request(path, { method = 'GET', body, token, _retried = false } = {}) {
  let res = await fetchOnce(path, method, body, token)

  // Un 401 con token mandado (no una contraseña mal escrita, que nunca manda
  // token) significa "venció". Se intenta renovar una sola vez antes de
  // resignarse y avisarle a AuthContext que hay que desloguear.
  if (res.status === 401 && token && !_retried && authHandlers) {
    const nuevoAccessToken = await renovarSesion()
    if (nuevoAccessToken) {
      res = await fetchOnce(path, method, body, nuevoAccessToken)
    }
  }

  if (res.status === 204) return null

  const data = await res.json().catch(() => null)

  if (!res.ok) {
    throw new Error(mensajeDeError(data?.detail, res.status))
  }

  return data
}

async function renovarSesion() {
  const refreshToken = authHandlers.getRefreshToken()
  if (!refreshToken) return null
  try {
    const tokens = await request('/auth/refresh', {
      method: 'POST',
      body: { refresh_token: refreshToken },
    })
    authHandlers.onTokensRefreshed(tokens)
    return tokens.access_token
  } catch {
    authHandlers.onAuthExpired()
    return null
  }
}

export const api = {
  register: (payload) => request('/auth/register', { method: 'POST', body: payload }),
  login: (payload) => request('/auth/login', { method: 'POST', body: payload }),
  refresh: (refreshToken) =>
    request('/auth/refresh', { method: 'POST', body: { refresh_token: refreshToken } }),
  logout: (refreshToken) =>
    request('/auth/logout', { method: 'POST', body: { refresh_token: refreshToken } }),
  googleLogin: (idToken) => request('/auth/google', { method: 'POST', body: { id_token: idToken } }),
  forgotPassword: (email) => request('/auth/forgot-password', { method: 'POST', body: { email } }),
  resetPassword: (token, newPassword) =>
    request('/auth/reset-password', {
      method: 'POST',
      body: { token, new_password: newPassword },
    }),
  me: (token) => request('/auth/me', { token }),
  verifyEmail: (token) => request('/auth/verify-email', { method: 'POST', body: { token } }),
  resendVerification: (email) =>
    request('/auth/resend-verification', { method: 'POST', body: { email } }),
  listSessions: (currentRefreshToken, token) =>
    request('/auth/sessions', {
      method: 'POST',
      body: { current_refresh_token: currentRefreshToken },
      token,
    }),
  revokeSession: (id, token) => request(`/auth/sessions/${id}`, { method: 'DELETE', token }),

  listRecipes: (params, token) => {
    const qs = new URLSearchParams(params).toString()
    return request(`/recipes${qs ? `?${qs}` : ''}`, { token })
  },
  getRecipe: (id, servings, token) => {
    const qs = servings ? `?servings=${servings}` : ''
    return request(`/recipes/${id}${qs}`, { token })
  },
  createRecipe: (payload, token) => request('/recipes', { method: 'POST', body: payload, token }),
  updateRecipe: (id, payload, token) =>
    request(`/recipes/${id}`, { method: 'PUT', body: payload, token }),
  deleteRecipe: (id, token) => request(`/recipes/${id}`, { method: 'DELETE', token }),
  publishRecipe: (id, token) => request(`/recipes/${id}/publish`, { method: 'PATCH', token }),

  listIngredients: (search) => {
    const qs = search ? `?search=${encodeURIComponent(search)}` : ''
    return request(`/ingredients${qs}`)
  },
  createIngredient: (payload, token) =>
    request('/ingredients', { method: 'POST', body: payload, token }),
}

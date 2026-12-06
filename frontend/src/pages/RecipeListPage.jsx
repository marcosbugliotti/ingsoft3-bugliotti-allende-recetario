import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../context/AuthContext.jsx'

function ClockIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="2" />
      <path d="M12 7v5l3 3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

function ServingsIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="8" r="3.2" stroke="currentColor" strokeWidth="2" />
      <path
        d="M5.5 20c0-3.6 3-5.5 6.5-5.5s6.5 1.9 6.5 5.5"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
      />
    </svg>
  )
}

export default function RecipeListPage() {
  const { token, isAuthenticated } = useAuth()
  const [search, setSearch] = useState('')
  const [mine, setMine] = useState(false)
  const [recipes, setRecipes] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const params = {}
      if (search.trim()) params.search = search.trim()
      if (mine) params.mine = 'true'
      const data = await api.listRecipes(params, token)
      setRecipes(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [search, mine, token])

  useEffect(() => {
    load()
  }, [load])

  function handleSearchSubmit(e) {
    e.preventDefault()
    load()
  }

  return (
    <div>
      <div className="list-header">
        <h1>Recetas</h1>
        <p className="list-subtitle">
          Buscá, guardá y ajustá las porciones de tus recetas favoritas.
        </p>
      </div>

      <div className="list-toolbar">
        <form className="search-form" onSubmit={handleSearchSubmit}>
          <input
            placeholder="Buscar por título o ingrediente..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button type="submit">Buscar</button>
        </form>

        <div className="list-toolbar-actions">
          {isAuthenticated && (
            <label className="filter-check">
              <input type="checkbox" checked={mine} onChange={(e) => setMine(e.target.checked)} />
              Solo mis recetas
            </label>
          )}

          {isAuthenticated && (
            <Link to="/recipes/new">
              <button type="button" className="btn-primary">
                + Nueva receta
              </button>
            </Link>
          )}
        </div>
      </div>

      {loading && <p className="muted-note">Cargando...</p>}
      {error && <p className="error">{error}</p>}

      {!loading && recipes.length === 0 && (
        <p className="muted-note">No hay recetas para mostrar.</p>
      )}

      <div className="recipe-grid">
        {recipes.map((r) => (
          <div className="recipe-card" key={r.id}>
            <Link to={`/recipes/${r.id}`} className="recipe-card-link">
              <div className="recipe-card-top">
                <strong>{r.title}</strong>
                <span className={`badge ${r.is_public ? 'public' : 'private'}`}>
                  {r.is_public ? 'Pública' : 'Privada'}
                </span>
              </div>
              <div className="recipe-card-meta">
                <span className="recipe-meta-item">
                  <ClockIcon /> {r.prep_time_minutes} min
                </span>
                <span className="recipe-meta-item">
                  <ServingsIcon /> {r.servings_base} porciones
                </span>
              </div>
            </Link>
          </div>
        ))}
      </div>
    </div>
  )
}

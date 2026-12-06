import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../context/AuthContext.jsx'
import { buildRecipePayload, canPublishRecipe, scaleIngredients } from '../lib/recipes.js'

function emptyRow() {
  return { key: Math.random().toString(36).slice(2), name: '', unit: '', quantity_base: '' }
}

export default function RecipeDetailPage({ mode }) {
  const isNew = mode === 'new'
  const { id } = useParams()
  const { token } = useAuth()
  const navigate = useNavigate()

  const [recipe, setRecipe] = useState(null)
  const [editing, setEditing] = useState(isNew)
  const [loading, setLoading] = useState(!isNew)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [servingsBase, setServingsBase] = useState(2)
  const [prepTime, setPrepTime] = useState(0)
  const [rows, setRows] = useState([emptyRow()])

  const [servingsRequested, setServingsRequested] = useState(2)
  const [checked, setChecked] = useState({})

  const isOwner = recipe?.is_owner ?? isNew

  useEffect(() => {
    if (isNew) return
    let cancelled = false
    setLoading(true)
    setError('')
    api
      .getRecipe(id, undefined, token)
      .then((data) => {
        if (cancelled) return
        setRecipe(data)
        setServingsRequested(data.servings_requested)
        setTitle(data.title)
        setDescription(data.description)
        setServingsBase(data.servings_base)
        setPrepTime(data.prep_time_minutes)
        setRows(
          data.ingredients.map((i) => ({
            key: String(i.ingredient.id),
            ingredientId: i.ingredient.id,
            name: i.ingredient.name,
            unit: i.ingredient.unit,
            quantity_base: i.quantity_base,
          })),
        )
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
    return () => {
      cancelled = true
    }
  }, [id, isNew, token])

  const scaledIngredients = useMemo(() => {
    if (!recipe) return []
    return scaleIngredients(recipe.ingredients, recipe.servings_base, servingsRequested)
  }, [recipe, servingsRequested])

  const canPublish = canPublishRecipe({ title, prepTime, rows })

  function updateRow(key, patch) {
    setRows((prev) => prev.map((r) => (r.key === key ? { ...r, ...patch } : r)))
  }

  function addRow() {
    setRows((prev) => [...prev, emptyRow()])
  }

  function removeRow(key) {
    setRows((prev) => prev.filter((r) => r.key !== key))
  }

  async function handleSave(e) {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      const payload = await buildRecipePayload(
        { title, description, servingsBase, prepTime, rows },
        api,
        token,
      )
      const saved = isNew
        ? await api.createRecipe(payload, token)
        : await api.updateRecipe(id, payload, token)

      if (isNew) {
        navigate(`/recipes/${saved.id}`)
      } else {
        setRecipe(saved)
        setServingsRequested(saved.servings_requested)
        setEditing(false)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handlePublish() {
    setSaving(true)
    setError('')
    try {
      const updated = await api.publishRecipe(id, token)
      setRecipe(updated)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete() {
    if (!window.confirm('¿Borrar esta receta?')) return
    await api.deleteRecipe(id, token)
    navigate('/')
  }

  if (loading) return <p>Cargando...</p>
  if (error && !recipe && !isNew) return <p className="error">{error}</p>

  if (editing) {
    return (
      <div className="recipe-form-shell">
        <button type="button" className="btn-back" onClick={() => navigate('/')}>
          ← Volver
        </button>
        <form className="recipe-form-card" onSubmit={handleSave}>
          <h1 className="recipe-form-title">{isNew ? 'Nueva receta' : 'Editar receta'}</h1>
          <div className="form-row">
            <label htmlFor="recipe-title">Título</label>
            <input
              id="recipe-title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
          </div>
          <div className="form-row">
            <label htmlFor="recipe-description">Descripción</label>
            <p className="field-hint">
              Un párrafo por línea: contá de qué se trata y, si querés, los pasos de la
              preparación — se muestran separados tal cual los escribas acá.
            </p>
            <textarea
              id="recipe-description"
              className="description-input"
              rows={10}
              placeholder={
                'Una breve reseña de la receta.\n\n1. Precalentá el horno a 180°C.\n2. Mezclá los ingredientes secos...\n3. ...'
              }
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>
          <div className="form-grid-2">
            <div className="form-row">
              <label htmlFor="recipe-servings-base">Porciones base</label>
              <input
                id="recipe-servings-base"
                type="number"
                min="1"
                value={servingsBase}
                onChange={(e) => setServingsBase(e.target.value)}
              />
            </div>
            <div className="form-row">
              <label htmlFor="recipe-prep-time">Tiempo de preparación (min)</label>
              <input
                id="recipe-prep-time"
                type="number"
                min="0"
                value={prepTime}
                onChange={(e) => setPrepTime(e.target.value)}
              />
            </div>
          </div>

          <div className="ingredients-section">
            <h3 className="ingredients-heading">Ingredientes</h3>
            {rows.map((row) => (
              <div className="ingredient-row" key={row.key}>
                <input
                  placeholder="Nombre"
                  value={row.name}
                  onChange={(e) =>
                    updateRow(row.key, { name: e.target.value, ingredientId: null })
                  }
                />
                <input
                  placeholder="Unidad (g, u, ml...)"
                  value={row.unit}
                  onChange={(e) => updateRow(row.key, { unit: e.target.value })}
                />
                <input
                  type="number"
                  step="0.01"
                  placeholder="Cantidad"
                  value={row.quantity_base}
                  onChange={(e) => updateRow(row.key, { quantity_base: e.target.value })}
                />
                <button
                  type="button"
                  className="btn-remove"
                  onClick={() => removeRow(row.key)}
                >
                  Quitar
                </button>
              </div>
            ))}
            <button type="button" className="btn-add-ingredient" onClick={addRow}>
              + Agregar ingrediente
            </button>
          </div>

          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}

          <div className="toolbar">
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? 'Guardando...' : 'Guardar'}
            </button>
            {!isNew && (
              <button type="button" onClick={() => setEditing(false)}>
                Cancelar
              </button>
            )}
          </div>
        </form>
      </div>
    )
  }

  if (!recipe) return null

  const descriptionParagraphs = recipe.description
    .split('\n')
    .filter((paragraph) => paragraph.trim().length > 0)

  return (
    <div className="recipe-view">
      <button type="button" className="btn-back" onClick={() => navigate('/')}>
        ← Volver
      </button>

      <header className="recipe-hero">
        <div className="recipe-hero-top">
          <span className={`badge ${recipe.is_public ? 'public' : 'private'}`}>
            {recipe.is_public ? 'Pública' : 'Privada'}
          </span>
        </div>
        <h1 className="recipe-title">{recipe.title}</h1>
        <div className="recipe-meta">
          <span className="recipe-meta-item">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="2" />
              <path d="M12 7v5l3 3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            {recipe.prep_time_minutes} min
          </span>
          <span className="recipe-meta-item">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="12" cy="8" r="3.2" stroke="currentColor" strokeWidth="2" />
              <path
                d="M5.5 20c0-3.6 3-5.5 6.5-5.5s6.5 1.9 6.5 5.5"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
              />
            </svg>
            {recipe.servings_base} porciones base
          </span>
        </div>
      </header>

      <div className="recipe-body">
        <div className="recipe-description">
          {descriptionParagraphs.map((paragraph, index) => (
            <p key={index}>{paragraph}</p>
          ))}
        </div>

        <aside className="recipe-ingredients">
          <div className="servings-control">
            <label className="servings-label" htmlFor="servings-requested">
              Porciones deseadas
            </label>
            <div className="stepper">
              <button
                type="button"
                aria-label="Quitar una porción"
                onClick={() => setServingsRequested((s) => Math.max(1, s - 1))}
              >
                −
              </button>
              <input
                id="servings-requested"
                type="number"
                min="1"
                value={servingsRequested}
                onChange={(e) => setServingsRequested(Math.max(1, Number(e.target.value) || 1))}
              />
              <button
                type="button"
                aria-label="Agregar una porción"
                onClick={() => setServingsRequested((s) => s + 1)}
              >
                +
              </button>
            </div>
          </div>

          <h3 className="ingredients-heading">Ingredientes</h3>
          <ul className="ingredient-list">
            {scaledIngredients.map((i) => (
              <li className="ingredient-item" key={i.ingredient.id}>
                <label>
                  <input
                    type="checkbox"
                    checked={Boolean(checked[i.ingredient.id])}
                    onChange={(e) =>
                      setChecked((prev) => ({ ...prev, [i.ingredient.id]: e.target.checked }))
                    }
                  />
                  <span
                    className="ingredient-text"
                    style={{ textDecoration: checked[i.ingredient.id] ? 'line-through' : 'none' }}
                  >
                    <strong>
                      {i.quantity_scaled} {i.ingredient.unit}
                    </strong>{' '}
                    de {i.ingredient.name}
                  </span>
                </label>
              </li>
            ))}
          </ul>
        </aside>
      </div>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {isOwner && (
        <div className="recipe-actions">
          <button type="button" onClick={() => setEditing(true)}>
            Editar
          </button>
          {!recipe.is_public && (
            <button
              type="button"
              className="btn-primary"
              onClick={handlePublish}
              disabled={!canPublish || saving}
              title={
                !canPublish
                  ? 'Completá título, tiempo de preparación > 0 y al menos un ingrediente'
                  : ''
              }
            >
              Publicar
            </button>
          )}
          <button type="button" className="btn-danger" onClick={handleDelete}>
            Borrar
          </button>
        </div>
      )}
    </div>
  )
}

const VISUAL_POINTS = [
  'Guardá las recetas que querés repetir.',
  'Escalá las porciones sin hacer la cuenta a mano.',
  'Tildá los ingredientes a medida que cocinás.',
]

export default function AuthVisualAside() {
  return (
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
      <svg className="auth-visual-mark" viewBox="0 0 120 120" fill="none" aria-hidden="true">
        <circle cx="60" cy="60" r="58" stroke="white" strokeWidth="1.5" />
        <path d="M40 30v22c0 6 4 10 8 10" stroke="white" strokeWidth="1.5" strokeLinecap="round" />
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
  )
}

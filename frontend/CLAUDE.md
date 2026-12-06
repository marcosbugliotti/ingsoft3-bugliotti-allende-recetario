# Frontend — guía para trabajo visual

Cualquier tarea que toque diseño o maquetado de este frontend (nuevas pantallas, rediseños, ajustes de estilos) debe:

1. **Consultar los skills de diseño antes de escribir CSS/JSX a ojo:**
   - `frontend-design` — criterio de diseño intencional: evita los defaults genéricos de IA (cream+terracota, cards SaaS idénticas, eyebrows en mayúsculas, gradientes decorativos), fuerza elegir paleta/tipografía/layout a propósito.
   - `webapp-testing` — para levantar la app (`npm run dev`) y revisar el resultado real en el navegador (Playwright o captura), no solo leer el código.

   Si no aparecen listados como skills disponibles en la sesión, instalarlos una vez:
   ```
   claude plugin marketplace add anthropics/skills
   claude plugin install example-skills@anthropic-agent-skills
   ```

2. **Mantener el sistema de diseño ya definido en `src/styles.css`** (no inventar un estilo nuevo por pantalla):
   - Paleta: papel `--paper`/`--paper-raised`, tinta `--ink`/`--ink-soft`/`--muted`, acento `--accent`/`--accent-dark` (verde tinta, no naranja/terracota), `--danger` solo para borrar/errores.
   - Tipografía: `--font-display` (Lora, serif) para `h1/h2/h3`, `--font-body` (sans del sistema) para todo lo demás. No sumar una tercera familia.
   - Radios (`--radius-sm/md/lg`) y hairlines (`--hairline`) ya definidos; reusar, no hardcodear valores sueltos.
   - Componentes reutilizables: `.btn-primary` / `.btn-danger` / `.btn-link` / `.btn-back`, `.form-row`, `.badge`, `.recipe-card`, `.ingredient-row`, `.stepper`.

3. **Toda pantalla tiene que andar en mobile y en desktop.** Los breakpoints usados hoy son 640/700/760/860/980px (ver `styles.css`). Antes de dar algo por terminado, probarlo angosto (~390px) y ancho (~1280px), no solo uno de los dos.

4. **No romper los selectores que usan los tests** (`e2e/recetas.spec.js`, `e2e/api.spec.js`): los textos exactos de labels, placeholders y botones (`Título`, `Descripción`, `Porciones base`, `Tiempo de preparación (min)`, `Nombre`, `Unidad (g, u, ml...)`, `Cantidad`, `Guardar`, `Cancelar`, `← Volver`, `Editar`, `Borrar`, `Publicar`, `Registrate`, `Registrarme`) se pueden restylear pero no renombrar ni mover de lugar (`htmlFor`/`id`) sin actualizar también el test.

No inventar campos o funcionalidades que no existen en el modelo de datos real (`backend/app/schemas.py`) solo porque quedarían lindos — si hace falta algo nuevo (foto, rating, pasos numerados, etc.), eso es una decisión de producto, no de estilos.

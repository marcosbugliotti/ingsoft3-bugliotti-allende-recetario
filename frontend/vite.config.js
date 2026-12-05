import { defineConfig } from 'vite'
import { configDefaults } from 'vitest/config'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'

// Proxy /api hacia el backend en desarrollo local (sin Docker).
// En produccion, ese mismo rol lo cumple nginx (ver frontend/nginx.conf).
export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      // Service worker solo en el build de producción: en dev (npm run dev)
      // nginx/vite no sirven HTTPS y el SW no aporta nada mientras se itera.
      devOptions: { enabled: false },
      manifest: {
        // id fijo: si el día de mañana esto se empaqueta (TWA/Capacitor)
        // para Play Store / App Store, el id es lo que identifica a la
        // app de forma estable aunque cambien start_url o el dominio.
        id: '/',
        name: 'Recetario',
        short_name: 'Recetario',
        description: 'Tu recetario, a la medida de tu mesa.',
        lang: 'es',
        start_url: '/',
        scope: '/',
        display: 'standalone',
        background_color: '#f2ecdf',
        theme_color: '#233a2c',
        categories: ['food', 'lifestyle'],
        icons: [
          { src: '/pwa/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/pwa/icon-512.png', sizes: '512x512', type: 'image/png' },
          {
            src: '/pwa/icon-512-maskable.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable',
          },
        ],
        // Capturas que piden tanto el "rich install UI" de Chrome/Android
        // como PWABuilder al empaquetar para las tiendas.
        screenshots: [
          {
            src: '/pwa/screenshot-mobile.png',
            sizes: '390x844',
            type: 'image/png',
            form_factor: 'narrow',
          },
          {
            src: '/pwa/screenshot-desktop.png',
            sizes: '1280x800',
            type: 'image/png',
            form_factor: 'wide',
          },
        ],
      },
      workbox: {
        // El shell (html/js/css/fuentes) se precachea: carga instantánea y
        // anda offline. La API NO se precachea: NetworkFirst, para que
        // siempre se intente traer datos frescos y solo se caiga al cache
        // si no hay red (ver recetas ya cargadas, no crear/editar offline).
        runtimeCaching: [
          {
            urlPattern: /\/api\/.*/,
            handler: 'NetworkFirst',
            options: {
              cacheName: 'api-cache',
              networkTimeoutSeconds: 5,
              cacheableResponse: { statuses: [0, 200] },
            },
          },
        ],
      },
    }),
  ],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'node',
    exclude: [...configDefaults.exclude, 'e2e/**'], // vitest NO toca los specs de Playwright (los DOS: el de api y el de navegador viven en e2e/)
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html', 'lcov', 'json-summary'],
      include: ['src/lib/**'],
      thresholds: { lines: 95, branches: 95, functions: 95 },
    },
  },
})

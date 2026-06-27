import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// In dev, the Vite server (5173) proxies /api to the FastAPI backend (8000),
// so the frontend calls same-origin paths in both dev and the single-container prod build.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
  build: {
    // Vite emits the production SPA here; the Docker build copies it into the
    // backend's app/static so one container serves API + UI.
    outDir: 'dist',
  },
})

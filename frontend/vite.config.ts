import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // Forward API calls to Flask during development (same origin, so cookies just work).
    proxy: { '/api': process.env.API_URL ?? 'http://localhost:8000' },
  },
})

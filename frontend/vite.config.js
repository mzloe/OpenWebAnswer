import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// TODO: Configure Vite build and dev server

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: process.env.REACT_APP_API_URL || 'http://localhost:8000',
        changeOrigin: true,
      }
    }
  }
})

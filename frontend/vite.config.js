import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src')
    }
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
        // Increase timeout for file uploads (10MB files can take time)
        timeout: 60000,
        proxyTimeout: 60000,
        // Handle WebSocket upgrade if needed
        ws: true,
        // Log proxy activity in development
        configure: (proxy, _options) => {
          proxy.on('error', (err, _req, _res) => {
            console.error('[Vite Proxy] Error:', err.message)
          })
          proxy.on('proxyReq', (proxyReq, req, _res) => {
            if (process.env.DEBUG_PROXY) {
              console.log('[Vite Proxy] →', req.method, req.url)
            }
          })
          proxy.on('proxyRes', (proxyRes, req, _res) => {
            if (process.env.DEBUG_PROXY) {
              console.log('[Vite Proxy] ←', proxyRes.statusCode, req.url)
            }
          })
        }
      }
    }
  },
  build: {
    outDir: '../backend/static',
    emptyOutDir: true,
    sourcemap: true
  }
})
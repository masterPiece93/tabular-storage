import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  // Load env vars so we can use them in config
  // VITE_API_PROXY_TARGET lets Docker override the proxy target
  // e.g. VITE_API_PROXY_TARGET=http://django:8000 (Docker service name)
  const env = loadEnv(mode, process.cwd(), '')
  const apiProxyTarget = env.VITE_API_PROXY_TARGET || 'http://localhost:8000'

  return {
    plugins: [react()],
    server: {
      port: 3000,
      host: true, // Allow connections from outside the container (required in Docker)
      proxy: {
        '/api': {
          target: apiProxyTarget,
          changeOrigin: true,
        },
      },
    },
  }
})

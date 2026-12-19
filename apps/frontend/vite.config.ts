import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'
import { fileURLToPath } from 'node:url'

export default defineConfig(({ mode }) => {
  const workspaceRoot = fileURLToPath(new URL('../..', import.meta.url))
  const env = loadEnv(mode, workspaceRoot, '')
  const devEnv = loadEnv('dev', workspaceRoot, '')
  const apiPort = env.LIBRARIAN_API_PORT ?? devEnv.LIBRARIAN_API_PORT ?? '8008'
  const proxyTarget =
    env.VITE_LIBRARIAN_PROXY_TARGET ??
    devEnv.VITE_LIBRARIAN_PROXY_TARGET ??
    `http://127.0.0.1:${apiPort}`

  return {
    base: '/librarian-app/',
    plugins: [react()],
    server: {
      allowedHosts: ['www.bcozmen.com'],
      port: Number(env.VITE_PORT ?? devEnv.VITE_PORT ?? 3000),
      proxy: {
        '/api': {
          target: proxyTarget,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api/, ''),
        },
      },
    },
  }
})
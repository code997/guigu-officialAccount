import nodeCrypto from 'node:crypto'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

if (!globalThis.crypto?.getRandomValues) {
  globalThis.crypto = {
    getRandomValues: (buffer: ArrayBufferView) =>
      nodeCrypto.randomFillSync(buffer as NodeJS.ArrayBufferView),
  } as Crypto
}

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 3000,
    proxy: {
      '/api': {
        target: process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
  },
  define: {
    'process.env': {},
  },
})

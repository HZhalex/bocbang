import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  // WebView2 updates itself, so the newest syntax is safe.
  build: { target: 'es2023', license: { fileName: 'licenses.md' } },
  server: { proxy: { '/api': 'http://127.0.0.1:8756' } },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
    setupFiles: ['src/test-setup.ts'],
  },
})

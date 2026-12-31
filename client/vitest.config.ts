import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    include: ['tests/a11y/*.spec.{ts,tsx}', 'tests/unit/**/*.test.ts'],
    globals: true,
  },
  // jsdom environment does not provide a network fetch; tests mock fetch
  // globally so AuthProvider / apiClient never make real HTTP requests.
})

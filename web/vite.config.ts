/// <reference types="vitest" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': process.env.TRILHA_API ?? 'http://localhost:8080' } },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/teste/setup.ts'],
    coverage: { provider: 'v8', reporter: ['text', 'json-summary'], include: ['src/**/*.{ts,tsx}'], exclude: ['src/teste/**', 'src/main.tsx', 'src/**/*.test.{ts,tsx}', 'src/tipos.ts'] },
  },
});

import { defineConfig, devices } from '@playwright/test';

// A pilha tem que estar no ar (docker compose up). Dentro do contêiner do Playwright, o host é host.docker.internal.
export default defineConfig({
  testDir: './testes',
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: true,
  workers: 4,
  retries: 0,
  reporter: [['list'], ['json', { outputFile: 'resultado/resultado.json' }]],
  outputDir: 'resultado/artefatos',
  use: {
    baseURL: process.env.TRILHA_URL ?? 'http://localhost:8080',
    locale: 'pt-BR',
    timezoneId: 'America/Sao_Paulo',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
    { name: 'celular-android', use: { ...devices['Pixel 7'] } },
    { name: 'celular-iphone', use: { ...devices['iPhone 14'] } },
  ],
});

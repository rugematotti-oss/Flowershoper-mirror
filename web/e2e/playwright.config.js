// Configuration Playwright : tests de bout en bout en taille ordinateur et téléphone

import { defineConfig, devices } from '@playwright/test';

// Adresse du site testé (Vite par défaut)
const baseURL = process.env.E2E_BASE_URL || 'http://localhost:5173';

export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['github'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL,
    trace: 'on-first-retry',
  },
  // Deux tailles d'écran : ordinateur et téléphone
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile', use: { ...devices['Pixel 7'] } },
  ],
  // Lance le site automatiquement s'il ne tourne pas déjà
  webServer: {
    command: 'npm --prefix ../client run dev',
    url: baseURL,
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});

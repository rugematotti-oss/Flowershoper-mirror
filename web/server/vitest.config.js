// Configuration de Vitest pour le serveur : tests Node et couverture minimale de 60 %

import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    environment: 'node',
    globals: true,
    include: ['test/**/*.test.js'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html', 'json-summary'],
      include: ['src/**/*.js'],
      exclude: ['src/index.js'],
      thresholds: { lines: 60, functions: 60, branches: 60, statements: 60 },
    },
  },
});

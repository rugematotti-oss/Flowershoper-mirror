// Configuration de Vite (serveur de dev) et de Vitest (tests unitaires + couverture)

import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

// Le fichier .env est à la racine du dépôt
const envDir = '../..';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, envDir, '');

  return {
    plugins: [react()],
    envDir,
    // Port du site et redirection des appels /api vers le serveur Node
    server: {
      host: true,
      port: Number(env.CLIENT_PORT || 5173),
      strictPort: true,
      proxy: {
        '/api': env.VITE_SERVER_URL || 'http://localhost:3000',
        '/socket.io': { target: env.VITE_SERVER_URL || 'http://localhost:3000', ws: true },
      },
    },
    // Tests dans un faux navigateur, couverture minimale de 60 %
    test: {
      environment: 'jsdom',
      globals: true,
      setupFiles: './src/test/setup.js',
      coverage: {
        provider: 'v8',
        reporter: ['text', 'html', 'json-summary'],
        include: ['src/**/*.{js,jsx}'],
        exclude: ['src/main.jsx', 'src/test/**', 'src/**/*.test.{js,jsx}'],
        thresholds: { lines: 60, functions: 60, branches: 60, statements: 60 },
      },
    },
  };
});

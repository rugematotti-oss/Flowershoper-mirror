// Tests de la configuration : valeurs par défaut et lecture de l'environnement

import path from 'node:path';
import { loadConfig } from '../src/config.js';

describe('loadConfig', () => {
  // Sans variable, le serveur garde des valeurs locales utilisables
  it('fournit des valeurs par défaut', () => {
    const config = loadConfig({});
    expect(config.port).toBe(3000);
    expect(config.aiApiUrl).toBe('http://localhost:8001');
    expect(config.aiTimeoutMs).toBe(800);
    expect(config.stripeSecretKey).toBe('');
  });

  // Les variables d'environnement remplacent les valeurs par défaut
  it('lit les variables fournies', () => {
    const config = loadConfig({
      SERVER_PORT: '4000',
      CLIENT_ORIGIN: 'http://site.test',
      AI_API_URL: 'http://ai.test:8000',
      AI_TIMEOUT_MS: '500',
      SQLITE_PATH: '/tmp/test.sqlite',
      DATA_DIR: '/tmp/data',
      STRIPE_SECRET_KEY: 'sk_test_x',
      STRIPE_WEBHOOK_SECRET: 'whsec_x',
    });
    expect(config.port).toBe(4000);
    expect(config.clientOrigin).toBe('http://site.test');
    expect(config.aiTimeoutMs).toBe(500);
    expect(config.sqlitePath).toBe(path.resolve('/tmp/test.sqlite'));
    expect(config.stripeWebhookSecret).toBe('whsec_x');
  });
});

// Test de la configuration par défaut

import { config } from '../src/config.js';

describe('config', () => {
  // Sans .env, le serveur garde des valeurs locales utilisables
  it('fournit un port et une URL d\'API IA', () => {
    expect(config.port).toBeTypeOf('number');
    expect(config.aiApiUrl).toMatch(/^http/);
  });
});

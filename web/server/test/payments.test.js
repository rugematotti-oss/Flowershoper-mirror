// Tests de POST /api/payments/checkout sans clé Stripe utilisable

import express from 'express';
import request from 'supertest';
import { config } from '../src/config.js';
import { paymentsRouter, hasStripeKey, CHECKOUT_UNAVAILABLE } from '../src/payments/stripe.js';

function app() {
  const server = express();
  server.use(express.json());
  server.use(paymentsRouter(null));
  return server;
}

const body = { lines: [{ product: { id: 'FS-0001', name: 'Pomme', price: 120 }, qty: 1 }], villagerId: 'V-0001' };

describe('POST /api/payments/checkout', () => {
  const original = config.stripeSecretKey;
  afterEach(() => {
    config.stripeSecretKey = original;
  });

  // clé absente ou valeur d'exemple : 503 avec un message clair, pas de 500
  it.each(['', 'sk_test_...', '  sk_test_...  '])('répond 503 si la clé vaut %j', async (key) => {
    config.stripeSecretKey = key;
    const response = await request(app()).post('/api/payments/checkout').send(body);
    expect(response.status).toBe(503);
    expect(response.body).toEqual({ error: CHECKOUT_UNAVAILABLE });
  });
});

describe('hasStripeKey', () => {
  it('accepte une vraie clé de test', () => {
    expect(hasStripeKey('sk_test_51Abc')).toBe(true);
  });

  it('refuse une clé absente ou la valeur d\'exemple', () => {
    expect(hasStripeKey(undefined)).toBe(false);
    expect(hasStripeKey('sk_test_...')).toBe(false);
  });
});

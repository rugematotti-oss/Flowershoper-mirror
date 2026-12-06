// Le message du serveur remonte jusqu'au panier quand le paiement est indisponible

import { afterEach, describe, expect, it, vi } from 'vitest';
import * as api from '../api.js';

const message = 'Paiement indisponible : clé Stripe de test non configurée (STRIPE_SECRET_KEY dans .env).';

describe('checkout', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('garde le message du serveur dans detail', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 503, json: async () => ({ error: message }) })));
    const err = await api.checkout([], 'V-0001').catch((e) => e);
    expect(err).toBeInstanceOf(api.ApiError);
    expect(err.status).toBe(503);
    expect(err.detail).toBe(message);
  });

  it('detail vaut null si le corps est illisible', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 500, json: async () => { throw new Error('x'); } })));
    const err = await api.checkout([], 'V-0001').catch((e) => e);
    expect(err.detail).toBeNull();
  });
});

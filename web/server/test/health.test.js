// Tests de la route /health

import request from 'supertest';
import { createApp } from '../src/app.js';

describe('GET /health', () => {
  // Le serveur répond « ok »
  it('répond 200 avec le statut ok', async () => {
    const response = await request(createApp()).get('/health');
    expect(response.status).toBe(200);
    expect(response.body).toEqual({ status: 'ok', service: 'server' });
  });
});

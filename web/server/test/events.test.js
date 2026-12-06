// Tests de POST /api/events : validation par le contrat, consentement, stockage et transmission à l'IA

import path from 'node:path';
import { randomUUID } from 'node:crypto';
import express from 'express';
import request from 'supertest';
import { openDatabase, createSchema } from '../src/db/import-csv.js';
import { loadEventValidators } from '../src/events/validate.js';
import { eventsRouter } from '../src/routes/events.js';

const validators = loadEventValidators(path.resolve(__dirname, '../../../contract'));

function event(name, payload, overrides = {}) {
  return {
    event_id: randomUUID(),
    name,
    villager_id: 'V-0042',
    session_id: 's-test',
    occurred_at: '2026-11-24T10:15:00Z',
    consent: name === 'feature_used' ? 'analytics' : 'personalization',
    simulated: false,
    payload,
    ...overrides,
  };
}

const viewed = (overrides) => event('product_viewed', { product_id: 'FS-0001' }, overrides);
const featureUsed = () => event('feature_used', { feature_name: 'search' });

function setup({ aiResponse = { ok: true, status: 202 } } = {}) {
  const db = openDatabase(':memory:');
  createSchema(db);
  const fetchImpl = vi.fn(async () => {
    if (aiResponse instanceof Error) throw aiResponse;
    return aiResponse;
  });
  const app = express();
  app.use(express.json());
  app.use(eventsRouter(db, { validators, aiApiUrl: 'http://ia.test', fetchImpl }));
  const statusOf = (id) => db.prepare('SELECT status FROM tracked_events WHERE id = ?').get(id)?.status;
  return { app, db, fetchImpl, statusOf };
}

const sentToAi = (fetchImpl) => fetchImpl.mock.calls.flatMap(([, opts]) => JSON.parse(opts.body).events);

describe('POST /api/events', () => {
  it('refuse un lot hors contrat sans rien stocker', async () => {
    const { app, db } = setup();
    for (const body of [{}, { events: [] }, { events: 'x' }, { events: [viewed()], extra: 1 }, { events: Array(51).fill(viewed()) }]) {
      const res = await request(app).post('/api/events').send(body);
      expect(res.status).toBe(422);
      expect(res.body.error.code).toBe('INVALID_REQUEST');
    }
    expect(db.prepare('SELECT COUNT(*) AS n FROM tracked_events').get().n).toBe(0);
  });

  it('rejette un à un les événements invalides et garde les autres', async () => {
    const { app, db } = setup();
    const ok = viewed();
    const res = await request(app).post('/api/events').send({
      events: [
        ok,
        { type: 'search', source: 'web' }, // ancien format du site, sans name
        viewed({ villager_id: '42' }),
        viewed({ payload: { product_id: 'FS-0001', extra: true } }),
        event('product_viewed', { product_id: 'FS-0001' }, { consent: 'analytics' }), // mauvais consentement
      ],
    });
    expect(res.status).toBe(202);
    expect(res.body).toMatchObject({ accepted: 1, rejected: 4 });
    expect(res.body.errors.map((e) => e.index)).toEqual([1, 2, 3, 4]);
    expect(db.prepare('SELECT id FROM tracked_events').all()).toEqual([{ id: ok.event_id }]);
  });

  it('répond 422 quand aucun événement n’est conforme', async () => {
    const { app } = setup();
    const res = await request(app).post('/api/events').send({ events: [{ name: 'product_viewed' }] });
    expect(res.status).toBe(422);
    expect(res.body.error.details[0].index).toBe(0);
  });

  it('transmet à l’IA les événements de personnalisation seulement', async () => {
    const { app, fetchImpl, statusOf } = setup();
    const perso = viewed();
    const analytics = featureUsed();
    const res = await request(app).post('/api/events').send({ events: [perso, analytics] });
    expect(res.status).toBe(202);
    expect(res.body).toEqual({ accepted: 2, rejected: 0 });

    await vi.waitFor(() => expect(statusOf(perso.event_id)).toBe('forwarded'));
    expect(fetchImpl).toHaveBeenCalledTimes(1);
    expect(fetchImpl.mock.calls[0][0]).toBe('http://ia.test/events');
    expect(sentToAi(fetchImpl)).toEqual([perso]);
    expect(statusOf(analytics.event_id)).toBe('accepted');
  });

  it('ne transmet rien à l’IA pour un lot uniquement analytique', async () => {
    const { app, fetchImpl } = setup();
    await request(app).post('/api/events').send({ events: [featureUsed()] }).expect(202);
    expect(fetchImpl).not.toHaveBeenCalled();
  });

  it('ne stocke ni ne retransmet un événement déjà reçu', async () => {
    const { app, db, fetchImpl, statusOf } = setup();
    const ev = viewed();
    await request(app).post('/api/events').send({ events: [ev] }).expect(202);
    await vi.waitFor(() => expect(statusOf(ev.event_id)).toBe('forwarded'));
    await request(app).post('/api/events').send({ events: [ev] }).expect(202);
    expect(db.prepare('SELECT COUNT(*) AS n FROM tracked_events').get().n).toBe(1);
    expect(fetchImpl).toHaveBeenCalledTimes(1);
  });

  it('garde l’événement en échec si l’IA refuse ou ne répond pas', async () => {
    for (const aiResponse of [{ ok: false, status: 503 }, new Error('ECONNREFUSED')]) {
      const { app, statusOf } = setup({ aiResponse });
      const ev = viewed();
      const res = await request(app).post('/api/events').send({ events: [ev] });
      expect(res.status).toBe(202);
      await vi.waitFor(() => expect(statusOf(ev.event_id)).toBe('failed'));
    }
  });

  it('accepte chaque type d’événement du contrat', async () => {
    const { app } = setup();
    const suggestion = { feature: 'usual', product_id: 'FS-0002', position: 0 };
    const events = [
      viewed(),
      event('search_performed', { query: 'pain', result_count: 3 }),
      event('cart_item_added', { product_id: 'FS-0001', quantity: 2, source: 'catalog' }),
      event('cart_item_removed', { product_id: 'FS-0001', quantity: 1 }),
      event('suggestion_shown', suggestion),
      event('suggestion_clicked', suggestion),
      event('suggestion_added_to_cart', { feature: 'buy-again', product_id: 'FS-0002' }),
      event('suggestion_dismissed', { feature: 'for-you', product_id: 'FS-0002' }),
      featureUsed(),
      viewed({ simulated: true, session_id: 'sim-1' }),
    ];
    const res = await request(app).post('/api/events').send({ events });
    expect(res.body).toEqual({ accepted: events.length, rejected: 0 });
  });
});

import express from 'express';
import cors from 'cors';
import { healthRouter } from './routes/health.js';
import { productsRouter } from './routes/products.js';
import { villagersRouter } from './routes/villagers.js';
import { sessionRouter } from './routes/session.js';
import { recommendationsRouter } from './routes/recommendations.js';
import { eventsRouter } from './routes/events.js';
import { backofficeRouter } from './routes/backoffice.js';
import { mydataRouter } from './routes/mydata.js';
import { webhookRouter, paymentsRouter } from './payments/stripe.js';
import { ensureDatabase } from './db/import-csv.js';
import { loadEventValidators } from './events/validate.js';
import { config } from './config.js';

let _db;
export function getDb() {
  if (!_db) _db = ensureDatabase(config.sqlitePath, config.dataDir);
  return _db;
}

export function createApp({ clientOrigin } = {}) {
  const db = getDb();
  const app = express();

  app.use(cors({ origin: clientOrigin, credentials: true }));

  // Webhook Stripe : corps brut requis, monté avant express.json()
  app.use(webhookRouter(db));

  app.use(express.json());

  app.use(healthRouter);
  app.use(productsRouter(db));
  app.use(villagersRouter(db));
  app.use(sessionRouter(db));
  app.use(recommendationsRouter(db, config));
  app.use(eventsRouter(db, {
    validators: loadEventValidators(config.contractDir),
    aiApiUrl: config.aiApiUrl,
    aiEventsTimeoutMs: config.aiEventsTimeoutMs,
  }));
  app.use(backofficeRouter(db));
  app.use(mydataRouter(db));
  app.use(paymentsRouter(db));

  return app;
}

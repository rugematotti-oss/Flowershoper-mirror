import express from 'express';
import cors from 'cors';
import { healthRouter } from './routes/health.js';
import { productsRouter } from './routes/products.js';
import { villagersRouter } from './routes/villagers.js';
import { sessionRouter } from './routes/session.js';
import { recommendationsRouter } from './routes/recommendations.js';
import { eventsRouter } from './routes/events.js';
import { ensureDatabase } from './db/import-csv.js';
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

  // Le webhook Stripe aura besoin du corps brut : il sera monté avant ce parseur JSON
  app.use(express.json());

  app.use(healthRouter);
  app.use(productsRouter(db));
  app.use(villagersRouter(db));
  app.use(sessionRouter(db));
  app.use(recommendationsRouter(db, config));
  app.use(eventsRouter());

  return app;
}

// Création de l'application Express (séparée du démarrage pour pouvoir la tester)

import express from 'express';
import cors from 'cors';
import { healthRouter } from './routes/health.js';

export function createApp({ clientOrigin } = {}) {
  const app = express();

  // Le site (Vite) peut appeler le serveur depuis son origine
  app.use(cors({ origin: clientOrigin }));

  // Le webhook Stripe aura besoin du corps brut : il sera monté avant ce parseur JSON
  app.use(express.json());

  // Routes
  app.use(healthRouter);

  return app;
}

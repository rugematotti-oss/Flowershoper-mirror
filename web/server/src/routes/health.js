// Route de santé : permet de vérifier que le serveur répond

import { Router } from 'express';

export const healthRouter = Router();

healthRouter.get('/health', (req, res) => {
  res.json({ status: 'ok', service: 'server' });
});

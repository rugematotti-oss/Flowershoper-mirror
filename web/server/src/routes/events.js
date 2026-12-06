import { Router } from 'express';

export function eventsRouter() {
  const router = Router();

  router.post('/api/events', (req, res) => {
    res.status(204).end();
  });

  return router;
}

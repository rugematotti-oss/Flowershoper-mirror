import { Router } from 'express';

const COOKIE = 'fs.session';

function getVillagerId(req) {
  const raw = req.headers.cookie ?? '';
  const match = raw.match(new RegExp(`(?:^|;\\s*)${COOKIE}=([^;]+)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export function sessionRouter(db) {
  const router = Router();

  router.get('/api/session', (req, res) => {
    const id = getVillagerId(req);
    if (!id) return res.status(401).json({ error: 'no session' });
    const row = db.prepare('SELECT id FROM villagers WHERE id = ?').get(id);
    if (!row) return res.status(404).json({ error: 'unknown villager' });
    res.json({ villagerId: id });
  });

  router.post('/api/session', (req, res) => {
    const { villagerId } = req.body ?? {};
    if (!villagerId) return res.status(422).json({ error: 'villagerId required' });
    const row = db.prepare('SELECT id FROM villagers WHERE id = ?').get(villagerId);
    if (!row) return res.status(404).json({ error: 'unknown villager' });
    res.setHeader('Set-Cookie', `${COOKIE}=${encodeURIComponent(villagerId)}; Path=/; HttpOnly; SameSite=Lax`);
    res.json({ villagerId });
  });

  router.delete('/api/session', (req, res) => {
    res.setHeader('Set-Cookie', `${COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0`);
    res.status(204).end();
  });

  return router;
}

import { Router } from 'express';

const SESSION_COOKIE = 'fs.session';
const ROLE_COOKIE = 'fs.role';
const NOOK_SECRET = process.env.NOOK_SECRET || 'nook-bells';

function parseCookie(req, name) {
  const raw = req.headers.cookie ?? '';
  const match = raw.match(new RegExp(`(?:^|;\\s*)${name}=([^;]+)`));
  return match ? decodeURIComponent(match[1]) : null;
}

function setCookies(res, villagerId, role) {
  const opts = 'Path=/; HttpOnly; SameSite=Lax';
  res.setHeader('Set-Cookie', [
    `${SESSION_COOKIE}=${encodeURIComponent(villagerId)}; ${opts}`,
    `${ROLE_COOKIE}=${encodeURIComponent(role)}; ${opts}`,
  ]);
}

function clearCookies(res) {
  const opts = 'Path=/; HttpOnly; SameSite=Lax; Max-Age=0';
  res.setHeader('Set-Cookie', [
    `${SESSION_COOKIE}=; ${opts}`,
    `${ROLE_COOKIE}=; ${opts}`,
  ]);
}

export function getSession(req) {
  return {
    villagerId: parseCookie(req, SESSION_COOKIE),
    role: parseCookie(req, ROLE_COOKIE) || 'villager',
  };
}

export function requireNook(req, res, next) {
  const { role } = getSession(req);
  if (role !== 'nook') return res.status(403).json({ error: "Réservé à l'équipe Nook" });
  next();
}

export function sessionRouter(db) {
  const router = Router();

  router.get('/api/session', (req, res) => {
    const { villagerId } = getSession(req);
    if (!villagerId) return res.status(401).json({ error: 'no session' });
    if (villagerId === 'NOOK') return res.json({ villagerId: 'NOOK', role: 'nook', name: 'Équipe Nook' });
    const row = db.prepare('SELECT id FROM villagers WHERE id = ?').get(villagerId);
    if (!row) return res.status(404).json({ error: 'unknown villager' });
    res.json({ villagerId, role: 'villager' });
  });

  router.post('/api/session', (req, res) => {
    const { villagerId } = req.body ?? {};
    if (!villagerId) return res.status(422).json({ error: 'villagerId required' });
    const row = db.prepare('SELECT id FROM villagers WHERE id = ?').get(villagerId);
    if (!row) return res.status(404).json({ error: 'unknown villager' });
    setCookies(res, villagerId, 'villager');
    res.json({ villagerId, role: 'villager' });
  });

  router.post('/api/session/nook', (req, res) => {
    const { secret } = req.body ?? {};
    if (secret !== NOOK_SECRET) return res.status(401).json({ error: 'Code invalide' });
    setCookies(res, 'NOOK', 'nook');
    res.json({ villagerId: 'NOOK', role: 'nook', name: 'Équipe Nook' });
  });

  router.delete('/api/session', (req, res) => {
    clearCookies(res);
    res.status(204).end();
  });

  return router;
}

import { Router } from 'express';
import { createHmac, randomBytes, timingSafeEqual } from 'node:crypto';

const SESSION_COOKIE = 'fs.session';
// Ancien cookie de rôle, lisible et modifiable par le navigateur : il n'est plus lu, seulement effacé
const LEGACY_ROLE_COOKIE = 'fs.role';
const NOOK_ID = 'NOOK';
const NOOK_SECRET = process.env.NOOK_SECRET || 'nook-bells';
// Clé de signature du cookie de session ; sans SESSION_SECRET, une clé aléatoire par démarrage
const SESSION_SECRET = process.env.SESSION_SECRET || randomBytes(32).toString('hex');

function parseCookie(header, name) {
  const match = (header ?? '').match(new RegExp(`(?:^|;\\s*)${name.replace('.', '\\.')}=([^;]+)`));
  if (!match) return null;
  try {
    return decodeURIComponent(match[1]);
  } catch {
    return null;
  }
}

function sign(value) {
  return createHmac('sha256', SESSION_SECRET).update(value).digest('base64url');
}

// Valeur du cookie : « <villagerId>.<signature> »
export function signSession(villagerId) {
  return `${villagerId}.${sign(villagerId)}`;
}

function verifySession(raw) {
  if (!raw) return null;
  const dot = raw.lastIndexOf('.');
  if (dot <= 0) return null;
  const villagerId = raw.slice(0, dot);
  const given = Buffer.from(raw.slice(dot + 1));
  const expected = Buffer.from(sign(villagerId));
  if (given.length !== expected.length || !timingSafeEqual(given, expected)) return null;
  return villagerId;
}

function setSessionCookie(res, villagerId) {
  res.setHeader('Set-Cookie', [
    `${SESSION_COOKIE}=${encodeURIComponent(signSession(villagerId))}; Path=/; HttpOnly; SameSite=Lax`,
    `${LEGACY_ROLE_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0`,
  ]);
}

function clearCookies(res) {
  const opts = 'Path=/; HttpOnly; SameSite=Lax; Max-Age=0';
  res.setHeader('Set-Cookie', [`${SESSION_COOKIE}=; ${opts}`, `${LEGACY_ROLE_COOKIE}=; ${opts}`]);
}

// Session lue depuis un en-tête Cookie : le rôle est déduit de l'identifiant signé, jamais d'un cookie client
export function sessionFromCookieHeader(header) {
  const villagerId = verifySession(parseCookie(header, SESSION_COOKIE));
  return { villagerId, role: villagerId === NOOK_ID ? 'nook' : 'villager' };
}

export function getSession(req) {
  return sessionFromCookieHeader(req.headers.cookie);
}

export function requireNook(req, res, next) {
  const { villagerId, role } = getSession(req);
  if (!villagerId) return res.status(401).json({ error: 'Non connecté' });
  if (role !== 'nook') return res.status(403).json({ error: "Réservé à l'équipe Nook" });
  next();
}

export function sessionRouter(db) {
  const router = Router();

  router.get('/api/session', (req, res) => {
    const { villagerId } = getSession(req);
    if (!villagerId) return res.status(401).json({ error: 'no session' });
    if (villagerId === NOOK_ID) return res.json({ villagerId: 'NOOK', role: 'nook', name: 'Équipe Nook' });
    const row = db.prepare('SELECT id FROM villagers WHERE id = ?').get(villagerId);
    if (!row) return res.status(404).json({ error: 'unknown villager' });
    res.json({ villagerId, role: 'villager' });
  });

  router.post('/api/session', (req, res) => {
    const { villagerId } = req.body ?? {};
    if (!villagerId) return res.status(422).json({ error: 'villagerId required' });
    const row = db.prepare('SELECT id FROM villagers WHERE id = ?').get(villagerId);
    if (!row) return res.status(404).json({ error: 'unknown villager' });
    setSessionCookie(res, villagerId);
    res.json({ villagerId, role: 'villager' });
  });

  router.post('/api/session/nook', (req, res) => {
    const { secret } = req.body ?? {};
    if (secret !== NOOK_SECRET) return res.status(401).json({ error: 'Code invalide' });
    setSessionCookie(res, NOOK_ID);
    res.json({ villagerId: 'NOOK', role: 'nook', name: 'Équipe Nook' });
  });

  router.delete('/api/session', (req, res) => {
    clearCookies(res);
    res.status(204).end();
  });

  return router;
}

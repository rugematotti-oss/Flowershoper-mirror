import { Router } from 'express';
import { getSession } from './session.js';
import { config } from '../config.js';

export function mydataRouter(db) {
  const router = Router();

  router.get('/api/mydata', (req, res) => {
    const { villagerId } = getSession(req);
    if (!villagerId || villagerId === 'NOOK') return res.status(401).json({ error: 'Non connecté' });

    const info = db.prepare('SELECT * FROM villagers WHERE id = ?').get(villagerId);
    if (!info) return res.status(404).json({ error: 'Villageois inconnu' });

    const purchases = db.prepare(
      'SELECT product_id, SUM(quantity) AS total FROM orders WHERE user_id = ? GROUP BY product_id ORDER BY total DESC'
    ).all(villagerId);

    const events = db.prepare(
      'SELECT name, payload, consent, created_at FROM tracked_events WHERE villager_id = ? ORDER BY created_at DESC LIMIT 50'
    ).all(villagerId);

    res.json({ info, purchases, events });
  });

  router.delete('/api/mydata', async (req, res) => {
    const { villagerId } = getSession(req);
    if (!villagerId || villagerId === 'NOOK') return res.status(401).json({ error: 'Non connecté' });

    db.prepare('DELETE FROM tracked_events WHERE villager_id = ?').run(villagerId);

    // Notify AI side
    try {
      const aiUrl = config.aiApiUrl;
      await fetch(`${aiUrl}/villagers/${encodeURIComponent(villagerId)}`, { method: 'DELETE' });
    } catch {}

    res.status(204).end();
  });

  return router;
}

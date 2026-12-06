import { Router } from 'express';
import { requireNook } from './session.js';

export function backofficeRouter(db) {
  const router = Router();

  // Vue 1 : ventes et stock
  router.get('/api/backoffice/sales', requireNook, (req, res) => {
    const topSellers = db.prepare(`
      SELECT o.product_id, p.name, SUM(o.quantity) AS total_sold
      FROM orders o JOIN products p ON p.id = o.product_id
      GROUP BY o.product_id ORDER BY total_sold DESC LIMIT 15
    `).all();

    const worstSellers = db.prepare(`
      SELECT o.product_id, p.name, SUM(o.quantity) AS total_sold
      FROM orders o JOIN products p ON p.id = o.product_id
      GROUP BY o.product_id ORDER BY total_sold ASC LIMIT 10
    `).all();

    const lowStock = db.prepare(`
      SELECT id, name, stock FROM products WHERE stock < 10 ORDER BY stock ASC LIMIT 20
    `).all();

    const outOfStock = db.prepare(`
      SELECT id, name, stock FROM products WHERE stock = 0 LIMIT 20
    `).all();

    const recentOrders = db.prepare(`
      SELECT id, villager_id, total_bells, status, created_at
      FROM confirmed_orders ORDER BY created_at DESC LIMIT 20
    `).all();

    res.json({ topSellers, worstSellers, lowStock, outOfStock, recentOrders });
  });

  // Vue 2 : données d'un villageois
  router.get('/api/backoffice/villager/:id', requireNook, (req, res) => {
    const id = req.params.id;
    const info = db.prepare('SELECT * FROM villagers WHERE id = ?').get(id);
    if (!info) return res.status(404).json({ error: 'Villageois inconnu' });

    const purchases = db.prepare(`
      SELECT product_id, SUM(quantity) AS total, COUNT(DISTINCT order_id) AS nb_orders
      FROM orders WHERE user_id = ? GROUP BY product_id ORDER BY total DESC LIMIT 20
    `).all(id);

    const events = db.prepare(`
      SELECT name, payload, consent, simulated, created_at
      FROM tracked_events WHERE villager_id = ? ORDER BY created_at DESC LIMIT 50
    `).all(id);

    const orders = db.prepare(`
      SELECT id, total_bells, status, created_at FROM confirmed_orders
      WHERE villager_id = ? ORDER BY created_at DESC LIMIT 20
    `).all(id);

    res.json({ info, purchases, events, orders });
  });

  // Vue 3 : flux de données (événements)
  router.get('/api/backoffice/dataflow', requireNook, (req, res) => {
    const { simulated = '0' } = req.query;
    const showSimulated = simulated === '1';

    const stats = db.prepare(`
      SELECT status, COUNT(*) AS count
      FROM tracked_events
      WHERE (? = 1 OR simulated = 0)
      GROUP BY status
    `).all(showSimulated ? 1 : 0);

    const recent = db.prepare(`
      SELECT name, villager_id, payload, consent, status, simulated, created_at
      FROM tracked_events
      WHERE (? = 1 OR simulated = 0)
      ORDER BY created_at DESC LIMIT 100
    `).all(showSimulated ? 1 : 0);

    const byType = db.prepare(`
      SELECT name, COUNT(*) AS count
      FROM tracked_events
      WHERE (? = 1 OR simulated = 0)
      GROUP BY name ORDER BY count DESC
    `).all(showSimulated ? 1 : 0);

    res.json({ stats, recent, byType });
  });

  // Vue 4 : recommandations et usage
  router.get('/api/backoffice/recos', requireNook, (req, res) => {
    const { simulated = '0' } = req.query;
    const showSimulated = simulated === '1';

    const features = ['popular', 'usual', 'buy-again', 'similar', 'for-you', 'cold-start'];
    const usage = features.map((feature) => {
      const shown = db.prepare(
        `SELECT COUNT(*) AS n FROM tracked_events WHERE name='suggestion_shown' AND json_extract(payload,'$.feature')=? AND (?=1 OR simulated=0)`
      ).get(feature, showSimulated ? 1 : 0).n;
      const clicked = db.prepare(
        `SELECT COUNT(*) AS n FROM tracked_events WHERE name='suggestion_clicked' AND json_extract(payload,'$.feature')=? AND (?=1 OR simulated=0)`
      ).get(feature, showSimulated ? 1 : 0).n;
      const added = db.prepare(
        `SELECT COUNT(*) AS n FROM tracked_events WHERE name='suggestion_added_to_cart' AND json_extract(payload,'$.feature')=? AND (?=1 OR simulated=0)`
      ).get(feature, showSimulated ? 1 : 0).n;
      const dismissed = db.prepare(
        `SELECT COUNT(*) AS n FROM tracked_events WHERE name='suggestion_dismissed' AND json_extract(payload,'$.feature')=? AND (?=1 OR simulated=0)`
      ).get(feature, showSimulated ? 1 : 0).n;
      return { feature, shown, clicked, added, dismissed };
    });

    const storeFeatures = db.prepare(
      `SELECT json_extract(payload,'$.feature_name') AS feature, COUNT(*) AS uses
       FROM tracked_events WHERE name='feature_used' AND (?=1 OR simulated=0)
       GROUP BY feature ORDER BY uses DESC`
    ).all(showSimulated ? 1 : 0);

    res.json({ usage, storeFeatures });
  });

  return router;
}

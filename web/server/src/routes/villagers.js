import { Router } from 'express';
import { getVillagerName } from '../db/villager-names.js';

export function villagersRouter(db) {
  const router = Router();

  router.get('/api/villagers', (req, res) => {
    const rows = db.prepare('SELECT id FROM villagers ORDER BY id').all();
    const items = rows.map((r) => {
      const { name, species } = getVillagerName(r.id);
      return { id: r.id, name, species };
    });
    res.json(items);
  });

  router.put('/api/villagers/:id/preferences', (req, res) => {
    const { id } = req.params;
    const { allergens = [], diets = [], favorite_categories = [] } = req.body ?? {};
    db.prepare(`
      UPDATE villagers SET declared_allergens = ?, declared_diets = ?, favorite_categories = ? WHERE id = ?
    `).run(allergens.join(','), diets.join(','), favorite_categories.join(','), id);
    res.status(204).end();
  });

  return router;
}

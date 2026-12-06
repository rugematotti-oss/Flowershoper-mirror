import { Router } from 'express';

export function productsRouter(db) {
  const router = Router();

  function toProduct(row) {
    return {
      id: row.id,
      name: row.name,
      category: row.subcategory || row.category || 'Divers',
      price: row.price,
      unit: row.unit || '',
      image: row.image || null,
      allergens: row.allergens
        ? row.allergens.split(/[|;,]/).map((a) => a.trim()).filter(Boolean)
        : [],
      stock: row.stock,
      brand: row.brand,
      nutriscore: row.nutriscore,
    };
  }

  router.get('/api/products', (req, res) => {
    const { q = '', category = '' } = req.query;
    let sql = 'SELECT * FROM products WHERE 1=1';
    const params = [];

    if (q) {
      sql += ' AND (name LIKE ? OR brand LIKE ? OR description LIKE ?)';
      const like = `%${q}%`;
      params.push(like, like, like);
    }
    if (category) {
      sql += ' AND subcategory = ?';
      params.push(category);
    }
    sql += ' ORDER BY name';

    const rows = db.prepare(sql).all(...params);
    const items = rows.map(toProduct);
    const categories = db.prepare("SELECT DISTINCT subcategory FROM products WHERE subcategory != '' ORDER BY subcategory").all().map((r) => r.subcategory);

    res.json({ items, categories });
  });

  router.get('/api/products/:id', (req, res) => {
    const row = db.prepare('SELECT * FROM products WHERE id = ?').get(req.params.id);
    if (!row) return res.status(404).json({ error: { code: 'NOT_FOUND', message: 'Produit introuvable' } });
    res.json(toProduct(row));
  });

  return router;
}

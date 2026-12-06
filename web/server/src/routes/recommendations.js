import { Router } from 'express';

const FEATURES = [
  { key: 'popular', title: "Populaires sur l'île", path: '/recommendations/popular' },
  { key: 'usual', title: 'Vos habituels', path: '/recommendations/usual' },
  { key: 'buy-again', title: "N'oubliez pas…", path: '/recommendations/buy-again' },
  { key: 'for-you', title: 'Choisi pour vous', path: '/recommendations/for-you' },
];

async function fetchFeature(aiBase, feature, villagerId, timeoutMs) {
  const url = `${aiBase}${feature.path}?villager_id=${encodeURIComponent(villagerId)}&k=5`;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(url, { signal: ctrl.signal });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export function recommendationsRouter(db, config) {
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
    };
  }

  router.get('/api/recommendations', async (req, res) => {
    const { villagerId } = req.query;
    if (!villagerId) return res.status(422).json({ error: 'villagerId required' });

    const sections = [];

    for (const feature of FEATURES) {
      const data = await fetchFeature(config.aiApiUrl, feature, villagerId, config.aiTimeoutMs);
      if (!data?.items?.length) continue;

      const items = data.items
        .map((it) => {
          const row = db.prepare('SELECT * FROM products WHERE id = ?').get(it.product_id);
          if (!row) return null;
          return { product: toProduct(row), reason: it.reason ?? null };
        })
        .filter(Boolean);

      if (items.length > 0) {
        sections.push({ key: feature.key, title: feature.title, items });
      }
    }

    res.json({ sections });
  });

  return router;
}

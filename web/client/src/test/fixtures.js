import { vi } from 'vitest';

export const villagers = [
  { id: 1, name: 'Marie', species: 'Chien' },
  { id: 2, name: 'Tom Nook', species: 'Tanuki' },
];

export const products = [
  { id: 10, name: 'Pommes', category: 'Fruits', price: 2.5, unit: 'kg', allergens: '' },
  { id: 11, name: 'Pain de mie', category: 'Boulangerie', price: 1.9, allergens: 'gluten;lait' },
  { id: 12, name: 'Navets', category: 'Légumes', price: 3, allergens: [] },
];

export const recommendations = {
  sections: [
    {
      key: 'usual',
      title: "N'oubliez pas…",
      items: [
        { product: products[1], reason: 'Vous en achetez chaque semaine' },
        { product: products[2], reason: 'Souvent acheté le dimanche' },
      ],
    },
    { key: 'empty', title: 'Vide', items: [] },
  ],
};

export function mockFetch(overrides = {}) {
  const routes = {
    'GET /api/villagers': villagers,
    'POST /api/session': { ok: true },
    'DELETE /api/session': null,
    'GET /api/products': { items: products },
    'GET /api/recommendations': recommendations,
    'POST /api/events': null,
    ...overrides,
  };

  const fn = vi.fn(async (url, opts = {}) => {
    const method = opts.method ?? 'GET';
    const path = url.split('?')[0];
    const productMatch = path.match(/^\/api\/products\/(.+)$/);
    let body;
    if (productMatch && !(`${method} ${path}` in routes)) {
      body = products.find((p) => String(p.id) === decodeURIComponent(productMatch[1]));
      if (!body) return { ok: false, status: 404, json: async () => ({}) };
    } else {
      body = routes[`${method} ${path}`];
    }
    if (body instanceof Error) return { ok: false, status: 503, json: async () => ({}) };
    if (body === null) return { ok: true, status: 204, json: async () => null };
    if (body === undefined) return { ok: false, status: 404, json: async () => ({}) };
    return { ok: true, status: 200, json: async () => body };
  });

  vi.stubGlobal('fetch', fn);
  return fn;
}

const BASE = '/api';

export class ApiError extends Error {
  constructor(status, message, detail = null) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

// message d'erreur renvoyé par le serveur, s'il est lisible
async function errorDetail(res) {
  try {
    const body = await res.json();
    return typeof body?.error === 'string' ? body.error : null;
  } catch {
    return null;
  }
}

async function request(path, { method = 'GET', body, signal } = {}) {
  const res = await fetch(`${BASE}${path}`, {
    method,
    signal,
    credentials: 'include',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new ApiError(res.status, `${method} ${path} → ${res.status}`, await errorDetail(res));
  if (res.status === 204) return null;
  return res.json();
}

const asList = (data, key) => (Array.isArray(data) ? data : data?.[key] ?? []);

export function normalizeProduct(p) {
  return {
    id: String(p.id ?? p.product_id),
    name: p.name ?? p.product_name ?? 'Produit',
    category: p.category ?? p.aisle ?? 'Divers',
    price: Number(p.price ?? 0),
    unit: p.unit ?? '',
    image: p.image ?? p.image_url ?? null,
    allergens: Array.isArray(p.allergens)
      ? p.allergens
      : String(p.allergens ?? '').split(/[;,|]/).map((a) => a.trim()).filter(Boolean),
  };
}

export async function getVillagers(signal) {
  const data = await request('/villagers', { signal });
  return asList(data, 'items').map((v) => ({
    id: String(v.id ?? v.villager_id),
    name: v.name ?? `Villageois ${v.id}`,
    species: v.species ?? '',
  }));
}

export function login(villagerId) {
  return request('/session', { method: 'POST', body: { villagerId } });
}

export function logout() {
  return request('/session', { method: 'DELETE' });
}

export async function getProducts({ q = '', category = '' } = {}, signal) {
  const params = new URLSearchParams();
  if (q) params.set('q', q);
  if (category) params.set('category', category);
  const qs = params.toString();
  const data = await request(`/products${qs ? `?${qs}` : ''}`, { signal });
  const items = asList(data, 'items').map(normalizeProduct);
  const categories = data?.categories ?? [...new Set(items.map((p) => p.category))].sort();
  return { items, categories };
}

export async function getProduct(id, signal) {
  return normalizeProduct(await request(`/products/${encodeURIComponent(id)}`, { signal }));
}

export async function getRecommendations(villagerId, signal) {
  try {
    const data = await request(`/recommendations?villagerId=${encodeURIComponent(villagerId)}`, { signal });
    return asList(data, 'sections')
      .map((s) => ({
        key: s.key ?? s.id ?? s.title,
        title: s.title ?? 'Pour vous',
        items: (s.items ?? []).map((it) => ({
          product: normalizeProduct(it.product ?? it),
          reason: it.reason ?? null,
        })),
      }))
      .filter((s) => s.items.length > 0);
  } catch (err) {
    if (err.name === 'AbortError') throw err;
    return [];
  }
}

// Lot d'événements au format du contrat ; lève une erreur pour que l'appelant garde le lot
export function sendEvents(events) {
  return request('/events', { method: 'POST', body: { events } });
}

export function loginNook(secret) {
  return request('/session/nook', { method: 'POST', body: { secret } });
}

export async function getSimilar(productId, villagerId, signal) {
  try {
    const params = new URLSearchParams({ product_id: productId });
    if (villagerId) params.set('villager_id', villagerId);
    const data = await request(`/recommendations/similar?${params}`, { signal });
    return (data?.sections ?? []).flatMap((s) => s.items ?? []).map((it) => ({
      product: normalizeProduct(it.product ?? it),
      reason: it.reason ?? 'Produit similaire',
    }));
  } catch {
    return [];
  }
}

export async function checkout(lines, villagerId) {
  return request('/payments/checkout', { method: 'POST', body: { lines, villagerId } });
}

export async function getMyData(signal) {
  return request('/mydata', { signal });
}

export async function eraseMyData() {
  return request('/mydata', { method: 'DELETE' });
}

export async function getBackofficeSales(signal) {
  return request('/backoffice/sales', { signal });
}

export async function getBackofficeVillager(id, signal) {
  return request(`/backoffice/villager/${encodeURIComponent(id)}`, { signal });
}

export async function getBackofficeDataflow(simulated, signal) {
  return request(`/backoffice/dataflow?simulated=${simulated ? 1 : 0}`, { signal });
}

export async function getBackofficeRecos(simulated, signal) {
  return request(`/backoffice/recos?simulated=${simulated ? 1 : 0}`, { signal });
}

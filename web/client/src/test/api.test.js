import { describe, expect, it } from 'vitest';
import * as api from '../api.js';
import { track, CONSENT_KEY } from '../lib/events.js';
import { load, save } from '../lib/storage.js';
import { formatPrice, pluralize } from '../lib/format.js';
import { mockFetch, products } from './fixtures.js';

describe('api', () => {
  it('normalise un produit venant du CSV', () => {
    expect(api.normalizeProduct({ product_id: 7, product_name: 'Thé', aisle: 'Boissons', price: '4.2', allergens: 'lait| soja' })).toEqual({
      id: '7',
      name: 'Thé',
      category: 'Boissons',
      price: 4.2,
      unit: '',
      image: null,
      allergens: ['lait', 'soja'],
    });
  });

  it('charge le catalogue et en déduit les rayons', async () => {
    const fetch = mockFetch();
    const { items, categories } = await api.getProducts({ q: 'pain', category: 'Boulangerie' });
    expect(fetch.mock.calls[0][0]).toBe('/api/products?q=pain&category=Boulangerie');
    expect(items).toHaveLength(products.length);
    expect(categories).toEqual(['Boulangerie', 'Fruits', 'Légumes']);
  });

  it('accepte une liste brute de villageois', async () => {
    mockFetch();
    expect(await api.getVillagers()).toEqual([
      { id: '1', name: 'Marie', species: 'Chien' },
      { id: '2', name: 'Tom Nook', species: 'Tanuki' },
    ]);
  });

  it('renvoie des recommandations vides si l’IA ne répond pas', async () => {
    mockFetch({ 'GET /api/recommendations': new Error('timeout') });
    expect(await api.getRecommendations('1')).toEqual([]);
  });

  it('filtre les sections vides', async () => {
    mockFetch();
    const sections = await api.getRecommendations('1');
    expect(sections).toHaveLength(1);
    expect(sections[0].items[0].reason).toBe('Vous en achetez chaque semaine');
  });

  it('lève une ApiError sur un produit inconnu', async () => {
    mockFetch();
    await expect(api.getProduct('999')).rejects.toBeInstanceOf(api.ApiError);
  });
});

describe('événements et utilitaires', () => {
  it('n’envoie rien sans consentement', () => {
    const fetch = mockFetch();
    expect(track('search', { query: 'x' })).toBe(false);
    expect(fetch).not.toHaveBeenCalled();
  });

  it('envoie l’événement avec consentement', () => {
    const fetch = mockFetch();
    save(CONSENT_KEY, { analytics: true });
    expect(track('search', { query: 'x' })).toBe(true);
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toMatchObject({ type: 'search', source: 'web', query: 'x' });
  });

  it('stockage tolérant', () => {
    localStorage.setItem('cassé', '{');
    expect(load('cassé', 1)).toBe(1);
    save('k', { a: 1 });
    expect(load('k')).toEqual({ a: 1 });
    save('k', null);
    expect(load('k', 'vide')).toBe('vide');
  });

  it('formate les prix et les pluriels', () => {
    expect(formatPrice(2.5).replace(/\s/g, ' ')).toBe('2,50 €');
    expect(pluralize(1, 'produit', 'produits')).toBe('1 produit');
    expect(pluralize(3, 'produit', 'produits')).toBe('3 produits');
  });
});

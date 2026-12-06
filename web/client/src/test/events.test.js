import { beforeEach, describe, expect, it, vi } from 'vitest';
import { CONSENT_KEY, MAX_BATCH, flush, getConsent, originToSource, pendingEvents, setConsent, track } from '../lib/events.js';
import { save } from '../lib/storage.js';
import { mockFetch } from './fixtures.js';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const sentBatches = (fetch) =>
  fetch.mock.calls.filter(([url]) => url === '/api/events').map(([, opts]) => JSON.parse(opts.body));

beforeEach(async () => {
  save('fs.villager', { id: 'V-0042', name: 'Marie', role: 'villager' });
  // vide la file laissée par un test précédent
  setConsent({ personalization: false, analytics: false });
  await flush();
  localStorage.removeItem(CONSENT_KEY);
});

describe('consentement', () => {
  it('n’envoie rien tant que le villageois n’a pas répondu', async () => {
    const fetch = mockFetch();
    expect(getConsent()).toBeNull();
    expect(track('product_viewed', { product_id: 'FS-0001' })).toBe(false);
    await flush();
    expect(fetch).not.toHaveBeenCalled();
  });

  it('applique chaque consentement à ses propres événements', () => {
    setConsent({ personalization: false, analytics: true });
    expect(track('product_viewed', { product_id: 'FS-0001' })).toBe(false);
    expect(track('feature_used', { feature_name: 'search' })).toBe(true);
    setConsent({ personalization: true, analytics: false });
    expect(track('product_viewed', { product_id: 'FS-0001' })).toBe(true);
    expect(track('feature_used', { feature_name: 'search' })).toBe(false);
  });

  it('garde un choix par villageois', () => {
    setConsent({ personalization: true, analytics: true });
    expect(getConsent('V-0042')).toEqual({ personalization: true, analytics: true });
    expect(getConsent('V-0007')).toBeNull();
  });

  it('abandonne les événements en attente quand le consentement est retiré', () => {
    setConsent({ personalization: true, analytics: true });
    track('product_viewed', { product_id: 'FS-0001' });
    track('feature_used', { feature_name: 'search' });
    setConsent({ personalization: false, analytics: true });
    expect(pendingEvents().map((e) => e.name)).toEqual(['feature_used']);
  });

  it('n’envoie rien pour l’équipe Nook ni un événement inconnu', () => {
    setConsent({ personalization: true, analytics: true });
    expect(track('inconnu', {})).toBe(false);
    save('fs.villager', { id: 'NOOK', role: 'nook' });
    expect(track('feature_used', { feature_name: 'search' })).toBe(false);
  });
});

describe('format du contrat', () => {
  it('construit l’enveloppe complète et envoie un lot { events }', async () => {
    const fetch = mockFetch();
    setConsent({ personalization: true, analytics: true });
    track('cart_item_added', { product_id: 'FS-0013', quantity: 2, source: 'suggestion' });
    track('feature_used', { feature_name: 'search' });
    await flush();

    const [batch] = sentBatches(fetch);
    expect(fetch.mock.calls[0][1].method).toBe('POST');
    expect(batch.events).toHaveLength(2);
    const [ev] = batch.events;
    expect(Object.keys(ev).sort()).toEqual(
      ['consent', 'event_id', 'name', 'occurred_at', 'payload', 'session_id', 'simulated', 'villager_id'],
    );
    expect(ev).toMatchObject({
      name: 'cart_item_added',
      villager_id: 'V-0042',
      consent: 'personalization',
      simulated: false,
      payload: { product_id: 'FS-0013', quantity: 2, source: 'suggestion' },
    });
    expect(ev.event_id).toMatch(UUID);
    expect(new Date(ev.occurred_at).toISOString()).toBe(ev.occurred_at);
    expect(ev.session_id).toMatch(/^s-/);
    expect(batch.events[1].session_id).toBe(ev.session_id);
    expect(batch.events[1].consent).toBe('analytics');
  });

  it(`découpe en lots de ${MAX_BATCH} au plus`, async () => {
    const fetch = mockFetch();
    setConsent({ personalization: true, analytics: true });
    for (let i = 0; i < MAX_BATCH + 5; i++) track('feature_used', { feature_name: 'search' });
    await flush();
    expect(sentBatches(fetch).map((b) => b.events.length)).toEqual([MAX_BATCH, 5]);
  });

  it('garde le lot en cas d’échec réseau', async () => {
    mockFetch({ 'POST /api/events': new Error('down') });
    setConsent({ personalization: true, analytics: true });
    track('feature_used', { feature_name: 'search' });
    await flush();
    expect(JSON.parse(sessionStorage.getItem('fs.events.pending'))).toHaveLength(1);
  });

  it('abandonne un lot refusé par le serveur (4xx)', async () => {
    mockFetch({ 'POST /api/events': undefined });
    setConsent({ personalization: true, analytics: true });
    track('feature_used', { feature_name: 'search' });
    await flush();
    expect(sessionStorage.getItem('fs.events.pending')).toBeNull();
  });

  it('utilise sendBeacon à la fermeture de la page', async () => {
    const sendBeacon = vi.fn(() => true);
    vi.stubGlobal('navigator', { ...navigator, sendBeacon });
    setConsent({ personalization: true, analytics: true });
    track('feature_used', { feature_name: 'search' });
    await flush({ beacon: true });
    expect(sendBeacon).toHaveBeenCalledWith('/api/events', expect.any(Blob));
  });

  it('traduit la provenance d’un ajout au panier', () => {
    expect(originToSource('reco:buy-again')).toEqual({ source: 'suggestion', feature: 'buy-again' });
    expect(originToSource('reco:inconnu')).toEqual({ source: 'suggestion', feature: null });
    expect(originToSource('product_page')).toEqual({ source: 'product_page', feature: null });
  });
});

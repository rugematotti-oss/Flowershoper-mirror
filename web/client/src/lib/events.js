// Événements du site (CONTRACT.md, section 4 ; contract/events.schema.json)
// Un événement n'est construit que si le villageois a donné le consentement qu'il requiert.
// Les événements sont envoyés par lots à POST /api/events.

import { sendEvents } from '../api.js';
import { load, save } from './storage.js';

// Consentements par villageois : { "V-0042": { personalization, analytics, updated_at } }
export const CONSENT_KEY = 'fs.consent';
const VILLAGER_KEY = 'fs.villager';
const SESSION_KEY = 'fs.session_id';
const PENDING_KEY = 'fs.events.pending';
const ENDPOINT = '/api/events';
export const MAX_BATCH = 50;
const FLUSH_DELAY_MS = 3000;

// Consentement requis par chaque événement du contrat
export const EVENT_CONSENT = {
  product_viewed: 'personalization',
  search_performed: 'personalization',
  cart_item_added: 'personalization',
  cart_item_removed: 'personalization',
  suggestion_shown: 'personalization',
  suggestion_clicked: 'personalization',
  suggestion_added_to_cart: 'personalization',
  suggestion_dismissed: 'personalization',
  feature_used: 'analytics',
};

// Fonctions de recommandation reconnues par le contrat
export const SUGGESTION_FEATURES = ['popular', 'usual', 'buy-again', 'similar', 'for-you', 'cold-start', 'search-rerank'];

// --- Consentement ---------------------------------------------------------

const listeners = new Set();
let snapshot = { raw: undefined, id: undefined, value: null };

function currentVillager() {
  const v = load(VILLAGER_KEY, null);
  return v?.id && v.role !== 'nook' ? v : null;
}

// Choix du villageois connecté, ou null s'il n'a pas encore répondu
export function getConsent(villagerId = currentVillager()?.id) {
  let raw = null;
  try {
    raw = localStorage.getItem(CONSENT_KEY);
  } catch {
    /* stockage indisponible */
  }
  if (snapshot.raw === raw && snapshot.id === villagerId) return snapshot.value;
  const entry = villagerId ? load(CONSENT_KEY, {})?.[villagerId] : null;
  const value = entry
    ? { personalization: entry.personalization === true, analytics: entry.analytics === true }
    : null;
  snapshot = { raw, id: villagerId, value };
  return value;
}

export function hasConsent(kind) {
  return getConsent()?.[kind] === true;
}

export function setConsent({ personalization, analytics }, villagerId = currentVillager()?.id) {
  if (!villagerId) return;
  const all = load(CONSENT_KEY, {}) ?? {};
  all[villagerId] = {
    personalization: personalization === true,
    analytics: analytics === true,
    updated_at: new Date().toISOString(),
  };
  save(CONSENT_KEY, all);
  // Un retrait prend effet immédiatement : les événements en attente concernés sont abandonnés
  dropWithoutConsent();
  listeners.forEach((fn) => fn());
}

export function subscribeConsent(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

// --- Construction ---------------------------------------------------------

function uuid() {
  if (typeof crypto.randomUUID === 'function') return crypto.randomUUID();
  // randomUUID n'existe pas hors contexte sécurisé (http:// autre que localhost)
  const b = crypto.getRandomValues(new Uint8Array(16));
  b[6] = (b[6] & 0x0f) | 0x40;
  b[8] = (b[8] & 0x3f) | 0x80;
  const h = [...b].map((x) => x.toString(16).padStart(2, '0')).join('');
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

function sessionId() {
  try {
    let id = sessionStorage.getItem(SESSION_KEY);
    if (!id) {
      id = `s-${uuid()}`;
      sessionStorage.setItem(SESSION_KEY, id);
    }
    return id;
  } catch {
    return `s-${uuid()}`;
  }
}

// Provenance d'un ajout au panier : « reco:<feature> » pour une suggestion
export function originToSource(origin = 'catalog') {
  if (origin.startsWith('reco:')) {
    const feature = origin.slice(5);
    return { source: 'suggestion', feature: SUGGESTION_FEATURES.includes(feature) ? feature : null };
  }
  return { source: origin, feature: null };
}

// --- File d'envoi ---------------------------------------------------------

let queue = [];
let timer = null;

function stillAllowed(event) {
  const consent = getConsent(event.villager_id);
  return consent?.[event.consent] === true;
}

function dropWithoutConsent() {
  queue = queue.filter(stillAllowed);
}

function persist(batch) {
  try {
    const pending = JSON.parse(sessionStorage.getItem(PENDING_KEY) ?? '[]');
    sessionStorage.setItem(PENDING_KEY, JSON.stringify([...pending, ...batch].slice(-500)));
  } catch {
    /* stockage indisponible : le lot est perdu */
  }
}

function restorePending() {
  try {
    const pending = JSON.parse(sessionStorage.getItem(PENDING_KEY) ?? '[]');
    sessionStorage.removeItem(PENDING_KEY);
    queue.push(...pending.filter(stillAllowed));
  } catch {
    /* rien à reprendre */
  }
}

function schedule() {
  if (!timer) timer = setTimeout(() => flush(), FLUSH_DELAY_MS);
}

// Envoie les événements en attente ; beacon = page en train de se fermer
export async function flush({ beacon = false } = {}) {
  clearTimeout(timer);
  timer = null;
  dropWithoutConsent();
  while (queue.length > 0) {
    const batch = queue.splice(0, MAX_BATCH);
    if (beacon && typeof navigator !== 'undefined' && navigator.sendBeacon) {
      const blob = new Blob([JSON.stringify({ events: batch })], { type: 'application/json' });
      if (!navigator.sendBeacon(ENDPOINT, blob)) persist(batch);
      continue;
    }
    try {
      await sendEvents(batch);
    } catch (err) {
      // 4xx : lot refusé par le contrat, le renvoyer ne changerait rien ; sinon on réessaiera
      if (!(err?.status >= 400 && err.status < 500)) persist(batch);
    }
  }
}

// Construit et met en file un événement ; renvoie false s'il n'est pas autorisé
export function track(name, payload = {}) {
  const consent = EVENT_CONSENT[name];
  const villager = currentVillager();
  if (!consent || !villager || getConsent(villager.id)?.[consent] !== true) return false;

  queue.push({
    event_id: uuid(),
    name,
    villager_id: villager.id,
    session_id: sessionId(),
    occurred_at: new Date().toISOString(),
    consent,
    simulated: false,
    payload,
  });
  if (queue.length >= MAX_BATCH) flush();
  else schedule();
  return true;
}

export function pendingEvents() {
  return [...queue];
}

if (typeof window !== 'undefined') {
  restorePending();
  if (queue.length) schedule();
  const onLeave = () => flush({ beacon: true });
  window.addEventListener('pagehide', onLeave);
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') onLeave();
  });
}

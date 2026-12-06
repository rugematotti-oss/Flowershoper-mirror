// POST /api/events : lot d'événements du site ou du simulateur (CONTRACT.md, section 4)
// 1. validation contre contract/events.schema.json (enveloppe, puis chaque événement)
// 2. consentement : le contrat impose le consentement de chaque type d'événement ;
//    seuls les événements « personalization » partent vers l'IA, « analytics » reste au serveur Web
// 3. stockage idempotent dans tracked_events, puis transmission asynchrone à l'API IA (POST /events)

import { Router } from 'express';
import { emit } from '../realtime/socket.js';

export const STATUS = { accepted: 'accepted', forwarded: 'forwarded', failed: 'failed' };

// Consentement dont l'IA a besoin ; les autres événements ne quittent pas le serveur Web
const AI_CONSENT = 'personalization';

export function eventsRouter(db, { validators, aiApiUrl, aiEventsTimeoutMs = 3000, fetchImpl = globalThis.fetch } = {}) {
  const router = Router();

  const insert = db.prepare(
    'INSERT OR IGNORE INTO tracked_events (id, name, villager_id, session_id, payload, consent, simulated, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)'
  );
  const setStatus = db.prepare('UPDATE tracked_events SET status = ? WHERE id = ?');

  const store = db.transaction((events) => {
    const fresh = [];
    for (const ev of events) {
      const { changes } = insert.run(
        ev.event_id, ev.name, ev.villager_id, ev.session_id,
        JSON.stringify(ev.payload), ev.consent, ev.simulated ? 1 : 0, STATUS.accepted,
      );
      // Un événement déjà reçu (même event_id) n'est ni restocké ni retransmis
      if (changes === 1) fresh.push(ev);
    }
    return fresh;
  });

  const markAll = db.transaction((events, status) => {
    for (const ev of events) setStatus.run(status, ev.event_id);
  });

  async function forwardToAi(events) {
    if (events.length === 0) return;
    let ok = false;
    try {
      const res = await fetchImpl(`${aiApiUrl}/events`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ events }),
        signal: AbortSignal.timeout(aiEventsTimeoutMs),
      });
      ok = res.ok;
    } catch {
      ok = false;
    }
    // En cas d'échec, l'événement reste dans tracked_events (statut failed) sans atteindre l'IA
    markAll(events, ok ? STATUS.forwarded : STATUS.failed);
    if (!ok) emit.backofficeEvents({ accepted: 0, rejected: 0, failed: events.length, at: new Date().toISOString() });
  }

  router.post('/api/events', (req, res) => {
    const body = req.body ?? {};
    const envelopeErrors = validators.checkEnvelope(body);
    if (envelopeErrors.length > 0) {
      return res.status(422).json({
        error: { code: 'INVALID_REQUEST', message: 'Lot hors contrat (events.schema.json)', details: envelopeErrors },
      });
    }

    const valid = [];
    const errors = [];
    body.events.forEach((ev, index) => {
      const problems = validators.checkEvent(ev);
      if (problems.length > 0) errors.push({ index, event_id: ev?.event_id ?? null, errors: problems });
      else valid.push(ev);
    });

    const fresh = store(valid);
    const accepted = valid.length;
    const rejected = errors.length;
    emit.backofficeEvents({ accepted, rejected, failed: 0, at: new Date().toISOString() });

    // Réponse sans attendre l'IA : la boutique ne dépend pas de sa disponibilité
    forwardToAi(fresh.filter((ev) => ev.consent === AI_CONSENT));

    if (accepted === 0) {
      return res.status(422).json({
        error: { code: 'INVALID_REQUEST', message: 'Aucun événement conforme au contrat', details: errors },
      });
    }
    res.status(202).json({ accepted, rejected, ...(rejected > 0 ? { errors } : {}) });
  });

  return router;
}

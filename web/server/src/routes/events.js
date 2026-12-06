import { Router } from 'express';
import { randomUUID } from 'node:crypto';
import { emit } from '../realtime/socket.js';

export function eventsRouter(db) {
  const router = Router();

  router.post('/api/events', (req, res) => {
    const { events = [] } = req.body ?? {};
    if (!Array.isArray(events)) return res.status(422).json({ error: 'events doit être un tableau' });

    const insert = db.prepare(
      'INSERT OR IGNORE INTO tracked_events (id, name, villager_id, session_id, payload, consent, simulated, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)'
    );

    let accepted = 0;
    let rejected = 0;
    const insertMany = db.transaction((evts) => {
      for (const ev of evts) {
        if (!ev.name) { rejected++; continue; }
        insert.run(
          ev.event_id || randomUUID(),
          ev.name,
          ev.villager_id ?? null,
          ev.session_id ?? null,
          JSON.stringify(ev.payload ?? {}),
          ev.consent ?? null,
          ev.simulated ? 1 : 0,
          'accepted'
        );
        accepted++;
      }
    });
    insertMany(events);

    emit.backofficeEvents({ accepted, rejected, failed: 0, at: new Date().toISOString() });

    res.status(204).end();
  });

  return router;
}

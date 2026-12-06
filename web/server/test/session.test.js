// Tests de la session : le rôle Nook vient du cookie signé, jamais d'un cookie modifiable par le client

import request from 'supertest';
import { createApp, getDb } from '../src/app.js';
import { signSession, sessionFromCookieHeader } from '../src/routes/session.js';

const app = createApp();
const villagerId = getDb().prepare('SELECT id FROM villagers LIMIT 1').get().id;

describe('session et back-office', () => {
  it('refuse le back-office sans session', async () => {
    const res = await request(app).get('/api/backoffice/sales');
    expect(res.status).toBe(401);
  });

  it('ignore un cookie fs.role=nook posé à la main', async () => {
    const res = await request(app).get('/api/backoffice/sales').set('Cookie', 'fs.role=nook');
    expect(res.status).toBe(401);
  });

  it('refuse un cookie de session NOOK non signé ou falsifié', async () => {
    for (const cookie of ['fs.session=NOOK; fs.role=nook', `fs.session=NOOK.${'x'.repeat(43)}`]) {
      const res = await request(app).get('/api/backoffice/sales').set('Cookie', cookie);
      expect(res.status).toBe(401);
    }
  });

  it('refuse un villageois connecté, même avec fs.role=nook', async () => {
    const agent = request.agent(app);
    await agent.post('/api/session').send({ villagerId }).expect(200);
    const res = await agent.get('/api/backoffice/sales').set('Cookie', 'fs.role=nook');
    expect(res.status).toBe(403);
  });

  it('ne transforme pas une signature de villageois en session Nook', async () => {
    const forged = signSession(villagerId).replace(villagerId, 'NOOK');
    expect(sessionFromCookieHeader(`fs.session=${encodeURIComponent(forged)}`).villagerId).toBeNull();
  });

  it('ouvre le back-office après connexion Nook', async () => {
    const agent = request.agent(app);
    await agent.post('/api/session/nook').send({ secret: 'mauvais' }).expect(401);
    await agent.post('/api/session/nook').send({ secret: 'nook-bells' }).expect(200);
    const sales = await agent.get('/api/backoffice/sales');
    expect(sales.status).toBe(200);
    expect(sales.body).toHaveProperty('topSellers');
    await agent.get('/api/backoffice/dataflow?simulated=1').expect(200);
    await agent.get('/api/backoffice/recos').expect(200);
    await agent.get(`/api/backoffice/villager/${villagerId}`).expect(200);
    await agent.get('/api/backoffice/villager/V-inconnu').expect(404);
    expect((await agent.get('/api/session')).body.role).toBe('nook');
  });

  it('lit et ferme la session villageois', async () => {
    const agent = request.agent(app);
    await agent.get('/api/session').expect(401);
    await agent.post('/api/session').send({}).expect(422);
    await agent.post('/api/session').send({ villagerId: 'V-inconnu' }).expect(404);
    const login = await agent.post('/api/session').send({ villagerId }).expect(200);
    expect(login.headers['set-cookie'].join(';')).not.toMatch(/fs\.role=villager/);
    expect((await agent.get('/api/session')).body).toEqual({ villagerId, role: 'villager' });
    await agent.delete('/api/session').expect(204);
    await agent.get('/api/session').expect(401);
  });
});

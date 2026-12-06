// Test de la connexion Socket.IO de base

import http from 'node:http';
import { io as connect } from 'socket.io-client';
import { attachSocket, emit } from '../src/realtime/socket.js';
import { signSession } from '../src/routes/session.js';

describe('Socket.IO', () => {
  let server;
  let io;
  let url;

  // Serveur temporaire sur un port libre
  beforeAll(async () => {
    server = http.createServer();
    io = attachSocket(server);
    await new Promise((resolve) => server.listen(0, resolve));
    url = `http://localhost:${server.address().port}`;
  });

  afterAll(() => {
    io.close();
    server.close();
  });

  // Un client qui se connecte reçoit le message d'accueil
  it('envoie server:hello à la connexion', async () => {
    const client = connect(url, { transports: ['websocket'] });
    const message = await new Promise((resolve) => client.on('server:hello', resolve));
    expect(message.connectedAt).toBeTypeOf('string');
    client.close();
  });

  // Seule une session Nook signée rejoint la salle du back-office
  it('réserve backoffice:events aux sessions Nook', async () => {
    const open = (cookie) =>
      new Promise((resolve) => {
        const client = connect(url, { transports: ['websocket'], extraHeaders: cookie ? { cookie } : {} });
        client.on('server:hello', () => resolve(client));
      });
    const nook = await open(`fs.session=${encodeURIComponent(signSession('NOOK'))}`);
    const intrus = await open('fs.role=nook');
    const received = { nook: 0, intrus: 0 };
    nook.on('backoffice:events', () => received.nook++);
    intrus.on('backoffice:events', () => received.intrus++);
    nook.emit('join:backoffice');
    intrus.emit('join:backoffice');
    await new Promise((r) => setTimeout(r, 100));

    emit.backofficeEvents({ accepted: 1, rejected: 0, failed: 0 });
    await new Promise((r) => setTimeout(r, 100));
    expect(received).toEqual({ nook: 1, intrus: 0 });
    nook.close();
    intrus.close();
  });
});

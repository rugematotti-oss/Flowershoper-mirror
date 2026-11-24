// Test de la connexion Socket.IO de base

import http from 'node:http';
import { io as connect } from 'socket.io-client';
import { attachSocket } from '../src/realtime/socket.js';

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
});

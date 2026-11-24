// Démarrage du serveur Web : HTTP + Socket.IO sur le même port

import http from 'node:http';
import { config } from './config.js';
import { createApp } from './app.js';
import { attachSocket } from './realtime/socket.js';

const app = createApp({ clientOrigin: config.clientOrigin });
const server = http.createServer(app);
attachSocket(server, { clientOrigin: config.clientOrigin });

server.listen(config.port, () => {
  console.log(`Serveur Flowshopper sur http://localhost:${config.port}`);
});

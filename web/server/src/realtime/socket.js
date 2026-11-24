// Connexion Socket.IO de base : stock, back-office et suggestions passeront par ici

import { Server } from 'socket.io';

export function attachSocket(httpServer, { clientOrigin } = {}) {
  const io = new Server(httpServer, { cors: { origin: clientOrigin } });

  // Accueil d'un client : on lui confirme la connexion
  io.on('connection', (socket) => {
    socket.emit('server:hello', { connectedAt: new Date().toISOString() });
  });

  return io;
}

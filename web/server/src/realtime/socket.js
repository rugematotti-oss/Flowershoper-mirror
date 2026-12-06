import { Server } from 'socket.io';
import { sessionFromCookieHeader } from '../routes/session.js';

let _io = null;

export function attachSocket(httpServer, { clientOrigin } = {}) {
  _io = new Server(httpServer, { cors: { origin: clientOrigin, credentials: true } });

  _io.on('connection', (socket) => {
    socket.emit('server:hello', { connectedAt: new Date().toISOString() });
    // Les salles sont attribuées d'après le cookie de session signé, pas d'après ce que le client annonce
    const session = sessionFromCookieHeader(socket.handshake.headers.cookie);
    socket.on('join:villager', (villagerId) => {
      if (session.role === 'villager' && session.villagerId && villagerId === session.villagerId) {
        socket.join(`villager:${villagerId}`);
      }
    });
    socket.on('join:backoffice', () => {
      if (session.role === 'nook') socket.join('backoffice');
    });
  });

  return _io;
}

export const emit = {
  stockUpdated: (productId, stock) =>
    _io?.emit('stock:updated', { product_id: productId, stock, out_of_stock: stock === 0 }),
  suggestionsRefresh: (villagerId) =>
    _io?.to(`villager:${villagerId}`).emit('suggestions:refresh', { villager_id: villagerId }),
  backofficeSales: (data) => _io?.to('backoffice').emit('backoffice:sales', data),
  backofficeEvents: (data) => _io?.to('backoffice').emit('backoffice:events', data),
};

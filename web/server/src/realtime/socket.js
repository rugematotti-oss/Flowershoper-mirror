import { Server } from 'socket.io';

let _io = null;

export function attachSocket(httpServer, { clientOrigin } = {}) {
  _io = new Server(httpServer, { cors: { origin: clientOrigin, credentials: true } });

  _io.on('connection', (socket) => {
    socket.emit('server:hello', { connectedAt: new Date().toISOString() });
    socket.on('join:villager', (villagerId) => {
      if (typeof villagerId === 'string' && villagerId.length < 20) socket.join(`villager:${villagerId}`);
    });
    socket.on('join:backoffice', () => socket.join('backoffice'));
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

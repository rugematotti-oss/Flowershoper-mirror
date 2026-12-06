import { io } from 'socket.io-client';

let _socket = null;

export function connectSocket(villagerId, role) {
  if (_socket?.connected) return _socket;
  _socket = io('/', { withCredentials: true, reconnectionDelay: 1000 });
  _socket.on('connect', () => {
    if (villagerId && role !== 'nook') _socket.emit('join:villager', villagerId);
    if (role === 'nook') _socket.emit('join:backoffice');
  });
  return _socket;
}

export function disconnectSocket() {
  _socket?.disconnect();
  _socket = null;
}

export function getSocket() {
  return _socket;
}

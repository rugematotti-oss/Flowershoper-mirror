import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import * as api from '../api.js';
import { load, save } from '../lib/storage.js';
import { connectSocket, disconnectSocket } from '../lib/socket.js';

const SessionContext = createContext(null);
const KEY = 'fs.villager';

export function SessionProvider({ children }) {
  const [villager, setVillager] = useState(() => load(KEY, null));

  useEffect(() => {
    if (villager) connectSocket(villager.id, villager.role);
    else disconnectSocket();
  }, [villager]);

  const signIn = useCallback(async (v) => {
    const data = await api.login(v.id).catch(() => null);
    const full = { ...v, role: data?.role ?? 'villager' };
    save(KEY, full);
    setVillager(full);
  }, []);

  const signInNook = useCallback(async (secret) => {
    const data = await api.loginNook(secret);
    const full = { id: data.villagerId, name: data.name ?? 'Équipe Nook', role: 'nook', species: '' };
    save(KEY, full);
    setVillager(full);
  }, []);

  const signOut = useCallback(async () => {
    await api.logout().catch(() => null);
    disconnectSocket();
    save(KEY, null);
    setVillager(null);
  }, []);

  const value = useMemo(() => ({ villager, signIn, signInNook, signOut }), [villager, signIn, signInNook, signOut]);
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error('useSession doit être utilisé dans <SessionProvider>');
  return ctx;
}

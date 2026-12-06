import { createContext, useCallback, useContext, useMemo, useState } from 'react';
import * as api from '../api.js';
import { load, save } from '../lib/storage.js';

const SessionContext = createContext(null);
const KEY = 'fs.villager';

export function SessionProvider({ children }) {
  const [villager, setVillager] = useState(() => load(KEY, null));

  const signIn = useCallback(async (v) => {
    await api.login(v.id).catch(() => null);
    save(KEY, v);
    setVillager(v);
  }, []);

  const signOut = useCallback(async () => {
    await api.logout().catch(() => null);
    save(KEY, null);
    setVillager(null);
  }, []);

  const value = useMemo(() => ({ villager, signIn, signOut }), [villager, signIn, signOut]);
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error('useSession doit être utilisé dans <SessionProvider>');
  return ctx;
}

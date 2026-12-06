import { createContext, useCallback, useContext, useEffect, useMemo, useReducer, useRef, useState } from 'react';
import { cartReducer, initialCart, cartCount, cartTotal } from './cartReducer.js';
import { load, save } from '../lib/storage.js';
import { track } from '../lib/events.js';
import { useSession } from './SessionContext.jsx';

const CartContext = createContext(null);

const storageKey = (villagerId) => `fs.cart.${villagerId ?? 'guest'}`;

export function CartProvider({ children }) {
  const { villager } = useSession();
  const key = storageKey(villager?.id);
  const [state, dispatch] = useReducer(cartReducer, initialCart, () => load(key, initialCart));
  const [announcement, setAnnouncement] = useState('');
  const [lastUndo, setLastUndo] = useState(null);
  const loadedKey = useRef(key);

  useEffect(() => {
    if (loadedKey.current !== key) {
      loadedKey.current = key;
      dispatch({ type: 'restore', state: load(key, initialCart) });
      return;
    }
    save(key, state);
  }, [key, state]);

  const withUndo = useCallback(
    (action, message) => {
      setLastUndo({ previous: state, message });
      dispatch(action);
      setAnnouncement(message);
    },
    [state],
  );

  const add = useCallback(
    (product, qty = 1, origin = 'catalog') => {
      withUndo({ type: 'add', product, qty }, `${product.name} ajouté au panier`);
      track('add_to_cart', { villagerId: villager?.id, productId: product.id, quantity: qty, origin });
    },
    [withUndo, villager],
  );

  const setQty = useCallback(
    (product, qty) => {
      dispatch({ type: 'set', id: product.id, qty });
      setAnnouncement(qty > 0 ? `${product.name} : quantité ${qty}` : `${product.name} retiré du panier`);
    },
    [],
  );

  const remove = useCallback(
    (product) => {
      withUndo({ type: 'remove', id: product.id }, `${product.name} retiré du panier`);
      track('remove_from_cart', { villagerId: villager?.id, productId: product.id });
    },
    [withUndo, villager],
  );

  const undo = useCallback(() => {
    if (!lastUndo) return;
    dispatch({ type: 'restore', state: lastUndo.previous });
    setAnnouncement('Action annulée');
    setLastUndo(null);
  }, [lastUndo]);

  const clear = useCallback(() => dispatch({ type: 'clear' }), []);

  const value = useMemo(
    () => ({
      lines: state.lines,
      count: cartCount(state),
      total: cartTotal(state),
      qtyOf: (id) => state.lines.find((l) => l.product.id === id)?.qty ?? 0,
      add,
      setQty,
      remove,
      clear,
      clearCart: clear,
      undo,
      lastUndo,
      dismissUndo: () => setLastUndo(null),
      announcement,
    }),
    [state, add, setQty, remove, clear, undo, lastUndo, announcement], // eslint-disable-line react-hooks/exhaustive-deps
  );

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}

export function useCart() {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error('useCart doit être utilisé dans <CartProvider>');
  return ctx;
}

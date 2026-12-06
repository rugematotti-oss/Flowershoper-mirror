import { createContext, useCallback, useContext, useEffect, useMemo, useReducer, useRef, useState } from 'react';
import { cartReducer, initialCart, cartCount, cartTotal } from './cartReducer.js';
import { load, save } from '../lib/storage.js';
import { originToSource, track } from '../lib/events.js';
import { useSession } from './SessionContext.jsx';

const CartContext = createContext(null);

const storageKey = (villagerId) => `fs.cart.${villagerId ?? 'guest'}`;

// Variation de quantité → cart_item_added / cart_item_removed (et suggestion_added_to_cart)
function trackQuantityChange(product, delta, origin) {
  if (delta > 0) {
    const { source, feature } = originToSource(origin);
    track('cart_item_added', { product_id: product.id, quantity: delta, source });
    if (feature) track('suggestion_added_to_cart', { feature, product_id: product.id });
  } else if (delta < 0) {
    track('cart_item_removed', { product_id: product.id, quantity: -delta });
  }
}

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
      trackQuantityChange(product, qty, origin);
    },
    [withUndo],
  );

  const setQty = useCallback(
    (product, qty, origin = 'catalog') => {
      const before = state.lines.find((l) => l.product.id === product.id)?.qty ?? 0;
      dispatch({ type: 'set', id: product.id, qty });
      setAnnouncement(qty > 0 ? `${product.name} : quantité ${qty}` : `${product.name} retiré du panier`);
      trackQuantityChange(product, qty - before, origin);
    },
    [state],
  );

  const remove = useCallback(
    (product) => {
      const before = state.lines.find((l) => l.product.id === product.id)?.qty ?? 0;
      withUndo({ type: 'remove', id: product.id }, `${product.name} retiré du panier`);
      trackQuantityChange(product, -before, 'cart');
    },
    [withUndo, state],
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

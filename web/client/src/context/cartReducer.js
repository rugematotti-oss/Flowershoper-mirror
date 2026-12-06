export const MAX_QTY = 99;

export const initialCart = { lines: [] };

const clamp = (n) => Math.max(0, Math.min(MAX_QTY, Math.floor(n)));

export function cartReducer(state, action) {
  switch (action.type) {
    case 'add': {
      const { product, qty = 1 } = action;
      const existing = state.lines.find((l) => l.product.id === product.id);
      if (existing) {
        return cartReducer(state, { type: 'set', id: product.id, qty: existing.qty + qty });
      }
      const q = clamp(qty);
      return q ? { lines: [...state.lines, { product, qty: q }] } : state;
    }
    case 'set': {
      const q = clamp(action.qty);
      if (q === 0) return { lines: state.lines.filter((l) => l.product.id !== action.id) };
      return { lines: state.lines.map((l) => (l.product.id === action.id ? { ...l, qty: q } : l)) };
    }
    case 'remove':
      return { lines: state.lines.filter((l) => l.product.id !== action.id) };
    case 'restore':
      return action.state ?? state;
    case 'clear':
      return initialCart;
    default:
      return state;
  }
}

export const cartCount = (state) => state.lines.reduce((n, l) => n + l.qty, 0);

export const cartTotal = (state) =>
  Math.round(state.lines.reduce((sum, l) => sum + l.product.price * l.qty, 0) * 100) / 100;

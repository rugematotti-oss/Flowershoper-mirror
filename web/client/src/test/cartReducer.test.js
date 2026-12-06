import { describe, expect, it } from 'vitest';
import { cartReducer, initialCart, cartCount, cartTotal, MAX_QTY } from '../context/cartReducer.js';

const apple = { id: 'a', name: 'Pomme', price: 0.4 };
const bread = { id: 'b', name: 'Pain', price: 1.15 };

describe('cartReducer', () => {
  it('ajoute puis cumule un produit', () => {
    let s = cartReducer(initialCart, { type: 'add', product: apple });
    s = cartReducer(s, { type: 'add', product: apple, qty: 2 });
    expect(s.lines).toEqual([{ product: apple, qty: 3 }]);
  });

  it('ignore un ajout à quantité nulle', () => {
    expect(cartReducer(initialCart, { type: 'add', product: apple, qty: 0 })).toBe(initialCart);
  });

  it('borne la quantité et retire à zéro', () => {
    let s = cartReducer(initialCart, { type: 'add', product: apple });
    s = cartReducer(s, { type: 'set', id: 'a', qty: 500 });
    expect(s.lines[0].qty).toBe(MAX_QTY);
    s = cartReducer(s, { type: 'set', id: 'a', qty: -3 });
    expect(s.lines).toHaveLength(0);
  });

  it('retire, restaure et vide', () => {
    const full = cartReducer(cartReducer(initialCart, { type: 'add', product: apple }), { type: 'add', product: bread });
    const removed = cartReducer(full, { type: 'remove', id: 'a' });
    expect(removed.lines.map((l) => l.product.id)).toEqual(['b']);
    expect(cartReducer(removed, { type: 'restore', state: full })).toBe(full);
    expect(cartReducer(removed, { type: 'restore' })).toBe(removed);
    expect(cartReducer(full, { type: 'clear' })).toEqual(initialCart);
    expect(cartReducer(full, { type: 'inconnu' })).toBe(full);
  });

  it('calcule le nombre d’articles et le total arrondi', () => {
    let s = cartReducer(initialCart, { type: 'add', product: apple, qty: 3 });
    s = cartReducer(s, { type: 'add', product: bread });
    expect(cartCount(s)).toBe(4);
    expect(cartTotal(s)).toBe(2.35);
  });
});

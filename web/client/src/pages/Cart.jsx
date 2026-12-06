import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useCart } from '../context/CartContext.jsx';
import { useSession } from '../context/SessionContext.jsx';
import QuantityControl from '../components/QuantityControl.jsx';
import ProductImage from '../components/ProductImage.jsx';
import { formatPrice, pluralize } from '../lib/format.js';
import { checkout } from '../api.js';

export default function Cart() {
  const { lines, count, total, setQty, remove } = useCart();
  const { villager } = useSession();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleCheckout() {
    setLoading(true);
    setError(null);
    try {
      const { url } = await checkout(
        lines.map(({ product, qty }) => ({ product, qty })),
        villager.id
      );
      window.location.href = url;
    } catch (err) {
      setError(err.detail || err.message ||'Impossible de lancer le paiement. Vérifiez la configuration Stripe.');
      setLoading(false);
    }
  }

  if (lines.length === 0) {
    return (
      <div className="empty">
        <h1>Votre panier est vide</h1>
        <Link to="/" className="btn btn--primary">Voir la boutique</Link>
      </div>
    );
  }

  return (
    <div className="cart">
      <h1>Panier</h1>
      <ul className="cart__lines">
        {lines.map(({ product, qty }) => (
          <li key={product.id} className="cart__line">
            <ProductImage product={product} size="sm" />
            <div className="cart__info">
              <Link to={`/produit/${product.id}`}>{product.name}</Link>
              <small>{formatPrice(product.price)} l'unité</small>
            </div>
            <QuantityControl product={product} qty={qty} onChange={(q) => setQty(product, q, 'cart')} />
            <span className="cart__subtotal">{formatPrice(product.price * qty)}</span>
            <button type="button" className="btn btn--ghost" onClick={() => remove(product)}>
              Retirer<span className="visually-hidden"> {product.name}</span>
            </button>
          </li>
        ))}
      </ul>
      <div className="cart__summary">
        <p>{pluralize(count, 'article', 'articles')} — <strong>Total : {formatPrice(total)}</strong></p>
        {error && <p role="alert" className="cart__error">{error}</p>}
        <button
          type="button"
          className="btn btn--primary btn--lg"
          onClick={handleCheckout}
          disabled={loading}
        >
          {loading ? 'Redirection…' : 'Passer au paiement'}
        </button>
        <p className="hint">Paiement sécurisé par Stripe (mode test — utilisez la carte 4242 4242 4242 4242)</p>
      </div>
    </div>
  );
}

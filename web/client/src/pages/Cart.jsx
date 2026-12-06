import { Link } from 'react-router-dom';
import { useCart } from '../context/CartContext.jsx';
import QuantityControl from '../components/QuantityControl.jsx';
import ProductImage from '../components/ProductImage.jsx';
import { formatPrice, pluralize } from '../lib/format.js';

export default function Cart({ onCheckout }) {
  const { lines, count, total, setQty, remove } = useCart();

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
            <QuantityControl product={product} qty={qty} onChange={(q) => setQty(product, q)} />
            <span className="cart__subtotal">{formatPrice(product.price * qty)}</span>
            <button type="button" className="btn btn--ghost" onClick={() => remove(product)}>
              Retirer<span className="visually-hidden"> {product.name}</span>
            </button>
          </li>
        ))}
      </ul>
      <div className="cart__summary">
        <p>
          {pluralize(count, 'article', 'articles')} — <strong>Total : {formatPrice(total)}</strong>
        </p>
        <button type="button" className="btn btn--primary btn--lg" onClick={onCheckout} disabled={!onCheckout}>
          Passer au paiement
        </button>
        {!onCheckout && <p className="hint">Le paiement Stripe arrive dans une prochaine étape.</p>}
      </div>
    </div>
  );
}

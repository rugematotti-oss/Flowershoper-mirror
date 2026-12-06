import { Link } from 'react-router-dom';
import { useCart } from '../context/CartContext.jsx';
import { usePreferences } from '../context/PreferencesContext.jsx';
import { formatPrice } from '../lib/format.js';
import QuantityControl from './QuantityControl.jsx';
import ProductImage from './ProductImage.jsx';

export default function ProductCard({ product, reason, origin = 'catalog', onOpen }) {
  const { qtyOf, add, setQty } = useCart();
  const { conflictsOf } = usePreferences();
  const qty = qtyOf(product.id);
  const conflicts = conflictsOf(product);

  return (
    <article className="card" aria-labelledby={`p-${origin}-${product.id}`}>
      <Link to={`/produit/${product.id}`} className="card__link" onClick={onOpen}>
        <ProductImage product={product} />
        <h3 id={`p-${origin}-${product.id}`} className="card__title">{product.name}</h3>
      </Link>
      {reason && <p className="card__reason">{reason}</p>}
      {conflicts.length > 0 && (
        <p className="card__warning" role="note">
          Contient : {conflicts.join(', ')}
        </p>
      )}
      <div className="card__footer">
        <span className="card__price">
          {formatPrice(product.price)}
          {product.unit && <small> / {product.unit}</small>}
        </span>
        {qty > 0 ? (
          <QuantityControl product={product} qty={qty} onChange={(q) => setQty(product, q, origin)} />
        ) : (
          <button type="button" className="btn btn--primary" onClick={() => add(product, 1, origin)}>
            Ajouter<span className="visually-hidden"> {product.name} au panier</span>
          </button>
        )}
      </div>
    </article>
  );
}

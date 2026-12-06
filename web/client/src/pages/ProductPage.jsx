import { useEffect } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getProduct, getSimilar } from '../api.js';
import useAsync from '../hooks/useAsync.js';
import { useCart } from '../context/CartContext.jsx';
import { useSession } from '../context/SessionContext.jsx';
import { usePreferences } from '../context/PreferencesContext.jsx';
import ProductImage from '../components/ProductImage.jsx';
import ProductCard from '../components/ProductCard.jsx';
import QuantityControl from '../components/QuantityControl.jsx';
import { formatPrice } from '../lib/format.js';
import { track } from '../lib/events.js';
import useSuggestionShown, { trackSuggestion } from '../hooks/useSuggestionShown.js';

export default function ProductPage() {
  const { id } = useParams();
  const { villager } = useSession();
  const { qtyOf, add, setQty } = useCart();
  const { conflictsOf } = usePreferences();
  const { status, data: product } = useAsync((signal) => getProduct(id, signal), [id]);
  const similar = useAsync(
    (signal) => product ? getSimilar(product.id, villager.id, signal) : Promise.resolve([]),
    [product?.id, villager.id]
  );

  useSuggestionShown('similar', (similar.data ?? []).map(({ product: p }) => p));

  useEffect(() => {
    if (product) track('product_viewed', { product_id: product.id });
  }, [product]);

  if (status === 'loading') return <p role="status">Chargement…</p>;
  if (status === 'error' || !product) {
    return (
      <div className="empty">
        <h1>Produit introuvable</h1>
        <Link to="/">Retour à la boutique</Link>
      </div>
    );
  }

  const qty = qtyOf(product.id);
  const conflicts = conflictsOf(product);

  return (
    <article className="product">
      <Link to="/" className="back">← Retour à la boutique</Link>
      <div className="product__body">
        <ProductImage product={product} size="lg" />
        <div>
          <p className="product__cat">{product.category}</p>
          <h1>{product.name}</h1>
          <p className="product__price">
            {formatPrice(product.price)}
            {product.unit && <small> / {product.unit}</small>}
          </p>
          {product.allergens.length > 0 && (
            <p><strong>Allergènes :</strong> {product.allergens.join(', ')}</p>
          )}
          {conflicts.length > 0 && (
            <p className="card__warning" role="note">
              Attention, ce produit contient un allergène que vous évitez : {conflicts.join(', ')}.
            </p>
          )}
          {qty > 0 ? (
            <QuantityControl product={product} qty={qty} onChange={(q) => setQty(product, q, 'product_page')} />
          ) : (
            <button
              type="button"
              className="btn btn--primary btn--lg"
              onClick={() => add(product, 1, 'product_page')}
            >
              Ajouter au panier
            </button>
          )}
        </div>
      </div>

      {similar.data?.length > 0 && (
        <section className="product__similar" aria-labelledby="similar-title">
          <h2 id="similar-title">Vous pourriez aussi aimer…</h2>
          <ul className="reco__list">
            {similar.data.map(({ product: p, reason }, position) => (
              <li key={p.id}>
                <ProductCard
                  product={p}
                  reason={reason}
                  origin="reco:similar"
                  onOpen={() => trackSuggestion('suggestion_clicked', 'similar', p, position)}
                />
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}

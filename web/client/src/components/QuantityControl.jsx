import { MAX_QTY } from '../context/cartReducer.js';

export default function QuantityControl({ product, qty, onChange }) {
  return (
    <div className="qty" role="group" aria-label={`Quantité de ${product.name}`}>
      <button type="button" onClick={() => onChange(qty - 1)} aria-label={`Retirer un ${product.name}`}>
        −
      </button>
      <span aria-live="polite" className="qty__value">{qty}</span>
      <button
        type="button"
        onClick={() => onChange(qty + 1)}
        disabled={qty >= MAX_QTY}
        aria-label={`Ajouter un ${product.name}`}
      >
        +
      </button>
    </div>
  );
}

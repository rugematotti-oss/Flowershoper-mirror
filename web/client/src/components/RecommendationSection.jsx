import { useState } from 'react';
import ProductCard from './ProductCard.jsx';
import useSuggestionShown, { trackSuggestion } from '../hooks/useSuggestionShown.js';

export default function RecommendationSection({ section }) {
  const [dismissed, setDismissed] = useState(new Set());

  const headingId = `reco-${section.key}`;
  const visible = section.items.filter(({ product }) => !dismissed.has(product.id));
  useSuggestionShown(section.key, visible.map(({ product }) => product));

  function dismiss(product) {
    trackSuggestion('suggestion_dismissed', section.key, product);
    setDismissed((prev) => new Set([...prev, product.id]));
  }

  if (visible.length === 0) return null;

  return (
    <section className="reco" aria-labelledby={headingId}>
      <h2 id={headingId}>{section.title}</h2>
      <ul className="reco__list">
        {visible.map(({ product, reason }, position) => (
          <li key={product.id} className="reco__item">
            <ProductCard
              product={product}
              reason={reason}
              origin={`reco:${section.key}`}
              onOpen={() => trackSuggestion('suggestion_clicked', section.key, product, position)}
            />
            <button
              type="button"
              className="btn btn--ghost reco__dismiss"
              onClick={() => dismiss(product)}
              aria-label={`Ignorer ${product.name}`}
            >
              Ignorer
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

import { useEffect, useRef } from 'react';
import { SUGGESTION_FEATURES, track } from '../lib/events.js';
import useConsent from './useConsent.js';

// Envoie suggestion_shown une seule fois par produit affiché pour une fonction de recommandation
export default function useSuggestionShown(feature, products) {
  const seen = useRef(new Set());
  const { consent } = useConsent();
  const ids = products.map((p) => p.id).join('|');
  useEffect(() => {
    if (!SUGGESTION_FEATURES.includes(feature)) return;
    products.forEach((product, position) => {
      if (seen.current.has(product.id)) return;
      // Marqué comme vu seulement s'il a été envoyé : un consentement donné ensuite le rattrape
      if (track('suggestion_shown', { feature, product_id: product.id, position })) seen.current.add(product.id);
    });
  }, [feature, ids, consent?.personalization]); // eslint-disable-line react-hooks/exhaustive-deps
}

export function trackSuggestion(name, feature, product, position) {
  if (!SUGGESTION_FEATURES.includes(feature)) return;
  const payload = { feature, product_id: product.id };
  if (Number.isInteger(position)) payload.position = position;
  track(name, payload);
}

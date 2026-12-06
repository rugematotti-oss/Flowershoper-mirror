import { useSyncExternalStore } from 'react';
import { getConsent, setConsent, subscribeConsent } from '../lib/events.js';

// Consentement du villageois connecté, mis à jour dès qu'il change
export default function useConsent() {
  const consent = useSyncExternalStore(subscribeConsent, () => getConsent());
  return { consent, setConsent };
}

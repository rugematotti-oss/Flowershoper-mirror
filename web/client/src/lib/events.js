import { sendEvent } from '../api.js';
import { load } from './storage.js';

export const CONSENT_KEY = 'fs.consent';

export function hasAnalyticsConsent() {
  return load(CONSENT_KEY, null)?.analytics === true;
}

export function track(type, payload = {}) {
  if (!hasAnalyticsConsent()) return false;
  sendEvent({ type, source: 'web', timestamp: new Date().toISOString(), ...payload });
  return true;
}

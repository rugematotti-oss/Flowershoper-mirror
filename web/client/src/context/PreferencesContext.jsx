import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { load, save } from '../lib/storage.js';

const KEY = 'fs.preferences';

export const defaultPreferences = {
  textSize: 'normal',
  highContrast: false,
  reduceMotion: false,
  simpleView: false,
  avoidAllergens: [],
};

export const ALLERGENS = ['gluten', 'lait', 'œufs', 'arachides', 'fruits à coque', 'soja', 'poisson', 'crustacés', 'céleri', 'moutarde', 'sésame'];

const PreferencesContext = createContext(null);

export function PreferencesProvider({ children }) {
  const [prefs, setPrefs] = useState(() => ({ ...defaultPreferences, ...load(KEY, {}) }));

  useEffect(() => {
    save(KEY, prefs);
    const root = document.documentElement;
    root.dataset.textSize = prefs.textSize;
    root.dataset.contrast = prefs.highContrast ? 'high' : 'normal';
    root.dataset.motion = prefs.reduceMotion ? 'reduce' : 'auto';
    root.dataset.view = prefs.simpleView ? 'simple' : 'full';
  }, [prefs]);

  const value = useMemo(
    () => ({
      prefs,
      update: (patch) => setPrefs((p) => ({ ...p, ...patch })),
      toggleAllergen: (a) =>
        setPrefs((p) => ({
          ...p,
          avoidAllergens: p.avoidAllergens.includes(a)
            ? p.avoidAllergens.filter((x) => x !== a)
            : [...p.avoidAllergens, a],
        })),
      reset: () => setPrefs(defaultPreferences),
      conflictsOf: (product) =>
        product.allergens.filter((a) => prefs.avoidAllergens.includes(a.toLowerCase())),
    }),
    [prefs],
  );

  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>;
}

export function usePreferences() {
  const ctx = useContext(PreferencesContext);
  if (!ctx) throw new Error('usePreferences doit être utilisé dans <PreferencesProvider>');
  return ctx;
}

import { useEffect, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { getProducts, getRecommendations } from '../api.js';
import useAsync from '../hooks/useAsync.js';
import useDebounce from '../hooks/useDebounce.js';
import { useSession } from '../context/SessionContext.jsx';
import { usePreferences } from '../context/PreferencesContext.jsx';
import ProductCard from '../components/ProductCard.jsx';
import RecommendationSection from '../components/RecommendationSection.jsx';
import { track } from '../lib/events.js';
import { pluralize } from '../lib/format.js';

const PAGE_SIZE = 48;

export default function Shop() {
  const { villager } = useSession();
  const { prefs, conflictsOf } = usePreferences();
  const [params, setParams] = useSearchParams();
  const q = params.get('q') ?? '';
  const category = params.get('categorie') ?? '';
  const hideConflicts = params.get('masquer') === '1';
  const debouncedQ = useDebounce(q);

  const catalog = useAsync((signal) => getProducts({ q: debouncedQ, category }, signal), [debouncedQ, category]);
  const recos = useAsync((signal) => getRecommendations(villager.id, signal), [villager.id]);

  // Recherche validée (après debounce) : une fois les résultats connus
  const resultCount = catalog.status === 'success' && catalog.data ? catalog.data.items.length : null;
  useEffect(() => {
    if (!debouncedQ || resultCount === null) return;
    track('search_performed', { query: debouncedQ.slice(0, 200), result_count: resultCount });
    track('feature_used', { feature_name: 'search' });
  }, [debouncedQ, resultCount]);

  const setParam = (key, value) => {
    if (key === 'categorie' && value) track('feature_used', { feature_name: 'filter_category' });
    if (key === 'masquer' && value) track('feature_used', { feature_name: 'hide_allergens' });
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
  };

  const products = useMemo(() => {
    const items = catalog.data?.items ?? [];
    return hideConflicts ? items.filter((p) => conflictsOf(p).length === 0) : items;
  }, [catalog.data, hideConflicts, conflictsOf]);

  const recoSections = (recos.data ?? []).map((s) => ({
    ...s,
    items: s.items.filter(({ product }) => conflictsOf(product).length === 0),
  })).filter((s) => s.items.length > 0);

  const showRecos = !q && !category && recoSections.length > 0;

  return (
    <div className="shop">
      <h1 className="visually-hidden">Boutique</h1>

      {showRecos && (
        <div className="recos">
          {(prefs.simpleView ? recoSections.slice(0, 1) : recoSections).map((s) => (
            <RecommendationSection key={s.key} section={s} />
          ))}
        </div>
      )}

      <section aria-labelledby="catalog-title" className="catalog">
        <div className="catalog__head">
          <h2 id="catalog-title">Tous les produits</h2>
          <form role="search" className="filters" onSubmit={(e) => e.preventDefault()}>
            <label htmlFor="q" className="visually-hidden">Rechercher un produit</label>
            <input
              id="q"
              type="search"
              placeholder="Rechercher un produit…"
              value={q}
              onChange={(e) => setParam('q', e.target.value)}
            />
            <label htmlFor="cat" className="visually-hidden">Rayon</label>
            <select id="cat" value={category} onChange={(e) => setParam('categorie', e.target.value)}>
              <option value="">Tous les rayons</option>
              {(catalog.data?.categories ?? []).map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
            {prefs.avoidAllergens.length > 0 && (
              <label className="checkbox">
                <input
                  type="checkbox"
                  checked={hideConflicts}
                  onChange={(e) => setParam('masquer', e.target.checked ? '1' : '')}
                />
                Masquer les produits avec mes allergènes
              </label>
            )}
          </form>
        </div>

        {catalog.status === 'loading' && <p role="status">Chargement du catalogue…</p>}
        {catalog.status === 'error' && <p role="alert">Le catalogue est indisponible pour le moment.</p>}
        {catalog.status === 'success' && (
          <>
            <p className="catalog__count" role="status">{pluralize(products.length, 'produit', 'produits')}</p>
            <ul className="grid">
              {products.slice(0, PAGE_SIZE).map((p) => (
                <li key={p.id}>
                  <ProductCard product={p} />
                </li>
              ))}
            </ul>
            {products.length > PAGE_SIZE && (
              <p className="catalog__more">Affinez votre recherche pour voir les {products.length - PAGE_SIZE} autres produits.</p>
            )}
          </>
        )}
      </section>
    </div>
  );
}

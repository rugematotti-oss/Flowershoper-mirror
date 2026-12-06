import { useState } from 'react';
import useAsync from '../hooks/useAsync.js';
import {
  getBackofficeSales, getBackofficeVillager,
  getBackofficeDataflow, getBackofficeRecos,
} from '../api.js';

function SalesView() {
  const { status, data } = useAsync((s) => getBackofficeSales(s), []);
  if (status === 'loading') return <p role="status">Chargement…</p>;
  if (status === 'error') return <p role="alert">Erreur de chargement.</p>;
  const { topSellers = [], lowStock = [], outOfStock = [], recentOrders = [] } = data ?? {};
  return (
    <div className="bo-view">
      <h2>Meilleures ventes</h2>
      <table><thead><tr><th>Produit</th><th>Nom</th><th>Total vendu</th></tr></thead>
        <tbody>{topSellers.map((r) => <tr key={r.product_id}><td>{r.product_id}</td><td>{r.name}</td><td>{r.total_sold}</td></tr>)}</tbody>
      </table>

      <h2>Stock faible (&lt; 10 unités)</h2>
      <table><thead><tr><th>Produit</th><th>Nom</th><th>Stock</th></tr></thead>
        <tbody>{lowStock.map((r) => <tr key={r.id}><td>{r.id}</td><td>{r.name}</td><td className={r.stock === 0 ? 'bo-danger' : 'bo-warn'}>{r.stock}</td></tr>)}</tbody>
      </table>

      <h2>Commandes récentes</h2>
      <table><thead><tr><th>ID</th><th>Villageois</th><th>Total (cloches)</th><th>Date</th></tr></thead>
        <tbody>{recentOrders.map((o) => <tr key={o.id}><td>{o.id}</td><td>{o.villager_id}</td><td>{o.total_bells}</td><td>{o.created_at?.slice(0,16)}</td></tr>)}</tbody>
      </table>
      {recentOrders.length === 0 && <p>Aucune commande confirmée pour l'instant.</p>}
    </div>
  );
}

function VillagerView() {
  const [search, setSearch] = useState('');
  const [villagerId, setVillagerId] = useState('');
  const { status, data } = useAsync((s) => villagerId ? getBackofficeVillager(villagerId, s) : Promise.resolve(null), [villagerId]);

  return (
    <div className="bo-view">
      <h2>Données d'un villageois</h2>
      <form onSubmit={(e) => { e.preventDefault(); setVillagerId(search.trim()); }} className="bo-search">
        <label htmlFor="villager-search" className="visually-hidden">Identifiant du villageois</label>
        <input id="villager-search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="V-0001" />
        <button type="submit" className="btn btn--primary">Rechercher</button>
      </form>
      {status === 'loading' && <p role="status">Chargement…</p>}
      {status === 'error' && <p role="alert">Villageois introuvable.</p>}
      {data && (
        <>
          <h3>Préférences déclarées</h3>
          <dl>
            <dt>Régimes</dt><dd>{data.info.declared_diets || '—'}</dd>
            <dt>Allergènes</dt><dd>{data.info.declared_allergens || '—'}</dd>
            <dt>Catégories favorites</dt><dd>{data.info.favorite_categories || '—'}</dd>
          </dl>
          <h3>Produits les plus achetés</h3>
          <table><thead><tr><th>Produit</th><th>Quantité totale</th><th>Nb commandes</th></tr></thead>
            <tbody>{data.purchases.slice(0,10).map((p) => <tr key={p.product_id}><td>{p.product_id}</td><td>{p.total}</td><td>{p.nb_orders}</td></tr>)}</tbody>
          </table>
          <h3>Événements ({data.events.length})</h3>
          <table><thead><tr><th>Événement</th><th>Consentement</th><th>Date</th></tr></thead>
            <tbody>{data.events.slice(0,20).map((e,i) => <tr key={i}><td>{e.name}</td><td>{e.consent}</td><td>{e.created_at?.slice(0,16)}</td></tr>)}</tbody>
          </table>
        </>
      )}
    </div>
  );
}

function DataflowView() {
  const [showSimulated, setShowSimulated] = useState(false);
  const { status, data } = useAsync((s) => getBackofficeDataflow(showSimulated, s), [showSimulated]);

  return (
    <div className="bo-view">
      <h2>Flux de données</h2>
      <label className="checkbox">
        <input type="checkbox" checked={showSimulated} onChange={(e) => setShowSimulated(e.target.checked)} />
        Inclure les sessions simulées
      </label>
      {status === 'loading' && <p role="status">Chargement…</p>}
      {status === 'error' && <p role="alert">Erreur.</p>}
      {data && (
        <>
          <h3>Statuts</h3>
          <table><thead><tr><th>Statut</th><th>Nombre</th></tr></thead>
            <tbody>{data.stats.map((s) => <tr key={s.status}><td>{s.status}</td><td>{s.count}</td></tr>)}</tbody>
          </table>
          <h3>Par type d'événement</h3>
          <table><thead><tr><th>Événement</th><th>Nombre</th></tr></thead>
            <tbody>{data.byType.map((r) => <tr key={r.name}><td>{r.name}</td><td>{r.count}</td></tr>)}</tbody>
          </table>
          <h3>100 événements récents</h3>
          <table><thead><tr><th>Événement</th><th>Villageois</th><th>Statut</th><th>Simulé</th><th>Date</th></tr></thead>
            <tbody>{data.recent.map((e,i) => (
              <tr key={i}>
                <td>{e.name}</td><td>{e.villager_id}</td><td>{e.status}</td>
                <td>{e.simulated ? 'Oui' : 'Non'}</td><td>{e.created_at?.slice(0,16)}</td>
              </tr>
            ))}</tbody>
          </table>
        </>
      )}
    </div>
  );
}

function RecosView() {
  const [showSimulated, setShowSimulated] = useState(false);
  const { status, data } = useAsync((s) => getBackofficeRecos(showSimulated, s), [showSimulated]);

  return (
    <div className="bo-view">
      <h2>Recommandations et usage</h2>
      <label className="checkbox">
        <input type="checkbox" checked={showSimulated} onChange={(e) => setShowSimulated(e.target.checked)} />
        Inclure les sessions simulées
      </label>
      {status === 'loading' && <p role="status">Chargement…</p>}
      {status === 'error' && <p role="alert">Erreur.</p>}
      {data && (
        <>
          <table aria-label="Usage des recommandations">
            <thead><tr><th>Fonctionnalité</th><th>Montrée</th><th>Cliquée</th><th>Ajoutée au panier</th><th>Ignorée</th></tr></thead>
            <tbody>
              {data.usage.map((r) => (
                <tr key={r.feature}>
                  <td>{r.feature}</td><td>{r.shown}</td><td>{r.clicked}</td><td>{r.added}</td><td>{r.dismissed}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {data.storeFeatures.length > 0 && (
            <>
              <h3>Fonctions de la boutique utilisées</h3>
              <table><thead><tr><th>Fonction</th><th>Utilisations</th></tr></thead>
                <tbody>{data.storeFeatures.map((r) => <tr key={r.feature}><td>{r.feature}</td><td>{r.uses}</td></tr>)}</tbody>
              </table>
            </>
          )}
        </>
      )}
    </div>
  );
}

const TABS = [
  { key: 'sales', label: 'Ventes & Stock', Component: SalesView },
  { key: 'villager', label: 'Données villageois', Component: VillagerView },
  { key: 'dataflow', label: 'Flux de données', Component: DataflowView },
  { key: 'recos', label: 'Recommandations', Component: RecosView },
];

export default function Backoffice() {
  const [tab, setTab] = useState('sales');
  const current = TABS.find((t) => t.key === tab);

  return (
    <div className="backoffice">
      <h1>Back-office Nook</h1>
      <nav className="bo-tabs" role="tablist" aria-label="Vues du back-office">
        {TABS.map((t) => (
          <button
            key={t.key}
            role="tab"
            aria-selected={tab === t.key}
            className={`bo-tab${tab === t.key ? ' bo-tab--active' : ''}`}
            onClick={() => setTab(t.key)}
          >
            {t.label}
          </button>
        ))}
      </nav>
      <div role="tabpanel">
        {current && <current.Component />}
      </div>
    </div>
  );
}

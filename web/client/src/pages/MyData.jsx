import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getMyData, eraseMyData } from '../api.js';
import useAsync from '../hooks/useAsync.js';
import { useSession } from '../context/SessionContext.jsx';

export default function MyData() {
  const { signOut } = useSession();
  const navigate = useNavigate();
  const [erasing, setErasing] = useState(false);
  const [erased, setErased] = useState(false);
  const { status, data } = useAsync((signal) => getMyData(signal), []);

  async function handleErase() {
    if (!confirm('Effacer toutes vos données ? Cette action est irréversible.')) return;
    setErasing(true);
    try {
      await eraseMyData();
      setErased(true);
      await signOut();
      navigate('/connexion');
    } catch {
      setErasing(false);
    }
  }

  if (erased) return <p>Vos données ont été effacées.</p>;

  return (
    <div className="mydata">
      <h1>Mes données</h1>
      <p>Conformément au RGPD, vous pouvez consulter et effacer toutes les données que Flowshopper détient sur vous.</p>

      {status === 'loading' && <p role="status">Chargement…</p>}
      {status === 'error' && <p role="alert">Impossible de charger vos données.</p>}
      {status === 'success' && data && (
        <>
          <section>
            <h2>Préférences déclarées</h2>
            <dl>
              <dt>Régimes</dt>
              <dd>{data.info.declared_diets || '(aucun)'}</dd>
              <dt>Allergènes</dt>
              <dd>{data.info.declared_allergens || '(aucun)'}</dd>
              <dt>Catégories favorites</dt>
              <dd>{data.info.favorite_categories || '(aucune)'}</dd>
            </dl>
          </section>

          <section>
            <h2>Produits achetés ({data.purchases.length})</h2>
            {data.purchases.length === 0 ? (
              <p>Aucun achat enregistré.</p>
            ) : (
              <table>
                <thead><tr><th>Produit</th><th>Total commandé</th></tr></thead>
                <tbody>
                  {data.purchases.slice(0, 20).map((p) => (
                    <tr key={p.product_id}><td>{p.product_id}</td><td>{p.total}</td></tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section>
            <h2>Événements collectés ({data.events.length})</h2>
            {data.events.length === 0 ? (
              <p>Aucun événement enregistré (vous n'avez pas donné votre consentement, ou aucun événement n'a encore été envoyé).</p>
            ) : (
              <table>
                <thead><tr><th>Événement</th><th>Consentement</th><th>Date</th></tr></thead>
                <tbody>
                  {data.events.slice(0, 20).map((e, i) => (
                    <tr key={i}><td>{e.name}</td><td>{e.consent}</td><td>{e.created_at?.slice(0, 16)}</td></tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        </>
      )}

      <div className="mydata__actions">
        <button
          type="button"
          className="btn btn--danger"
          onClick={handleErase}
          disabled={erasing}
        >
          {erasing ? 'Effacement…' : 'Effacer toutes mes données'}
        </button>
      </div>
    </div>
  );
}

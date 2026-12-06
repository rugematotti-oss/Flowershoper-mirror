import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getVillagers } from '../api.js';
import useAsync from '../hooks/useAsync.js';
import { useSession } from '../context/SessionContext.jsx';

export default function Login() {
  const { signIn } = useSession();
  const navigate = useNavigate();
  const [filter, setFilter] = useState('');
  const villagers = useAsync((signal) => getVillagers(signal), []);

  const shown = useMemo(() => {
    const f = filter.trim().toLowerCase();
    return (villagers.data ?? []).filter((v) => !f || v.name.toLowerCase().includes(f));
  }, [villagers.data, filter]);

  const choose = async (v) => {
    await signIn(v);
    navigate('/');
  };

  return (
    <main id="main" className="login" tabIndex={-1}>
      <h1>
        <span aria-hidden="true">🍃</span> Flowshopper
      </h1>
      <p className="login__intro">L'épicerie de l'île de Tom Nook. Qui fait ses courses aujourd'hui ?</p>

      <label htmlFor="villager-search">Rechercher un villageois</label>
      <input
        id="villager-search"
        type="search"
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
        autoComplete="off"
      />

      {villagers.status === 'loading' && <p role="status">Chargement des villageois…</p>}
      {villagers.status === 'error' && (
        <p role="alert">Impossible de charger les villageois. Vérifiez que le serveur est lancé.</p>
      )}
      {villagers.status === 'success' && shown.length === 0 && <p>Aucun villageois trouvé.</p>}

      <ul className="login__list">
        {shown.slice(0, 60).map((v) => (
          <li key={v.id}>
            <button type="button" className="villager" onClick={() => choose(v)}>
              <span className="villager__avatar" aria-hidden="true">{v.name.charAt(0)}</span>
              <span>
                {v.name}
                {v.species && <small>{v.species}</small>}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </main>
  );
}

import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getVillagers } from '../api.js';
import useAsync from '../hooks/useAsync.js';
import { useSession } from '../context/SessionContext.jsx';

export default function Login() {
  const { signIn, signInNook } = useSession();
  const navigate = useNavigate();
  const [filter, setFilter] = useState('');
  const [nookMode, setNookMode] = useState(false);
  const [nookSecret, setNookSecret] = useState('');
  const [nookError, setNookError] = useState('');
  const villagers = useAsync((signal) => getVillagers(signal), []);

  const shown = useMemo(() => {
    const f = filter.trim().toLowerCase();
    return (villagers.data ?? []).filter((v) => !f || v.name.toLowerCase().includes(f) || v.id.toLowerCase().includes(f));
  }, [villagers.data, filter]);

  const choose = async (v) => {
    await signIn(v);
    navigate('/');
  };

  const handleNookLogin = async (e) => {
    e.preventDefault();
    setNookError('');
    try {
      await signInNook(nookSecret);
      navigate('/back-office');
    } catch {
      setNookError('Code invalide. Le code par défaut est « nook-bells ».');
    }
  };

  return (
    <main id="main" className="login" tabIndex={-1}>
      <h1><span aria-hidden="true">🍃</span> Flowshopper</h1>
      <p className="login__intro">L'épicerie de l'île de Tom Nook. Qui fait ses courses aujourd'hui ?</p>

      {!nookMode ? (
        <>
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
                  <span>{v.name}{v.species && <small>{v.species}</small>}</span>
                </button>
              </li>
            ))}
          </ul>

          <div className="login__nook">
            <button type="button" className="btn btn--ghost" onClick={() => setNookMode(true)}>
              Accès équipe Nook
            </button>
          </div>
        </>
      ) : (
        <form className="login__nook-form" onSubmit={handleNookLogin}>
          <h2>Connexion équipe Nook</h2>
          <label htmlFor="nook-secret">Code d'accès</label>
          <input
            id="nook-secret"
            type="password"
            value={nookSecret}
            onChange={(e) => setNookSecret(e.target.value)}
            autoComplete="current-password"
            placeholder="Code secret"
          />
          {nookError && <p role="alert" className="login__error">{nookError}</p>}
          <div className="login__nook-actions">
            <button type="button" className="btn btn--ghost" onClick={() => setNookMode(false)}>
              ← Retour
            </button>
            <button type="submit" className="btn btn--primary">Se connecter</button>
          </div>
        </form>
      )}
    </main>
  );
}

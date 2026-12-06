import { NavLink, Outlet, Link } from 'react-router-dom';
import { useCart } from '../context/CartContext.jsx';
import { useSession } from '../context/SessionContext.jsx';
import UndoToast from './UndoToast.jsx';
import ConsentBanner from './ConsentBanner.jsx';

function CartBadge({ count }) {
  return (
    <span className="badge" aria-hidden={count === 0}>{count}</span>
  );
}

export default function Layout() {
  const { count, announcement } = useCart();
  const { villager, signOut } = useSession();
  const isNook = villager?.role === 'nook';
  const cartLabel = `Panier, ${count} article${count > 1 ? 's' : ''}`;

  return (
    <>
      <a href="#main" className="skip-link">Aller au contenu</a>
      <header className="topbar">
        <Link to={isNook ? '/back-office' : '/'} className="brand">
          <span aria-hidden="true">🍃</span> Flowshopper
        </Link>
        <nav aria-label="Navigation principale" className="topbar__nav">
          {isNook ? (
            <NavLink to="/back-office">Back-office</NavLink>
          ) : (
            <>
              <NavLink to="/" end>Boutique</NavLink>
              <NavLink to="/preferences">Mes préférences</NavLink>
              <NavLink to="/mes-donnees">Mes données</NavLink>
              <NavLink to="/panier" aria-label={cartLabel}>
                Panier <CartBadge count={count} />
              </NavLink>
            </>
          )}
        </nav>
        {villager && (
          <div className="topbar__user">
            <span>{isNook ? 'Équipe Nook' : `Bonjour, ${villager.name}`}</span>
            <button type="button" className="btn btn--ghost" onClick={signOut}>
              {isNook ? 'Déconnexion' : 'Changer de villageois'}
            </button>
          </div>
        )}
      </header>

      <main id="main" tabIndex={-1}>
        {!isNook && <ConsentBanner />}
        <Outlet />
      </main>

      {!isNook && (
        <nav aria-label="Navigation mobile" className="bottomnav">
          <NavLink to="/" end>
            <span aria-hidden="true">🏪</span> Boutique
          </NavLink>
          <NavLink to="/preferences">
            <span aria-hidden="true">⚙️</span> Préférences
          </NavLink>
          <NavLink to="/panier" aria-label={cartLabel}>
            <span aria-hidden="true">🧺</span> Panier <CartBadge count={count} />
          </NavLink>
        </nav>
      )}

      <UndoToast />
      <div className="visually-hidden" aria-live="polite" role="status">
        {announcement}
      </div>
    </>
  );
}

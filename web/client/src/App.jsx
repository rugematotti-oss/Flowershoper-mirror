import { useEffect } from 'react';
import { Navigate, Route, Routes, useLocation, Link } from 'react-router-dom';
import { SessionProvider, useSession } from './context/SessionContext.jsx';
import { CartProvider } from './context/CartContext.jsx';
import { PreferencesProvider } from './context/PreferencesContext.jsx';
import Layout from './components/Layout.jsx';
import Login from './pages/Login.jsx';
import Shop from './pages/Shop.jsx';
import ProductPage from './pages/ProductPage.jsx';
import Cart from './pages/Cart.jsx';
import Preferences from './pages/Preferences.jsx';
import MyData from './pages/MyData.jsx';
import Backoffice from './pages/Backoffice.jsx';
import OrderSuccess from './pages/OrderSuccess.jsx';

const TITLES = {
  '/': 'Boutique',
  '/panier': 'Panier',
  '/preferences': 'Mes préférences',
  '/mes-donnees': 'Mes données',
  '/back-office': 'Back-office',
  '/connexion': 'Connexion',
  '/commande/succes': 'Commande confirmée',
};

function RouteEffects() {
  const { pathname } = useLocation();
  useEffect(() => {
    document.title = `${TITLES[pathname] ?? 'Produit'} — Flowshopper`;
    window.scrollTo?.(0, 0);
    document.getElementById('main')?.focus({ preventScroll: true });
  }, [pathname]);
  return null;
}

function RequireVillager({ children }) {
  const { villager } = useSession();
  return villager ? children : <Navigate to="/connexion" replace />;
}

function RequireNook({ children }) {
  const { villager } = useSession();
  if (!villager) return <Navigate to="/connexion" replace />;
  if (villager.role !== 'nook') return <Navigate to="/" replace />;
  return children;
}

function NotFound() {
  return (
    <div className="empty">
      <h1>Page introuvable</h1>
      <Link to="/">Retour à la boutique</Link>
    </div>
  );
}

export function AppRoutes() {
  return (
    <>
      <RouteEffects />
      <Routes>
        <Route path="/connexion" element={<Login />} />
        <Route
          path="/back-office"
          element={
            <RequireNook>
              <Layout />
            </RequireNook>
          }
        >
          <Route index element={<Backoffice />} />
        </Route>
        <Route
          element={
            <RequireVillager>
              <Layout />
            </RequireVillager>
          }
        >
          <Route index element={<Shop />} />
          <Route path="produit/:id" element={<ProductPage />} />
          <Route path="panier" element={<Cart />} />
          <Route path="commande/succes" element={<OrderSuccess />} />
          <Route path="preferences" element={<Preferences />} />
          <Route path="mes-donnees" element={<MyData />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </>
  );
}

export default function App() {
  return (
    <SessionProvider>
      <PreferencesProvider>
        <CartProvider>
          <AppRoutes />
        </CartProvider>
      </PreferencesProvider>
    </SessionProvider>
  );
}

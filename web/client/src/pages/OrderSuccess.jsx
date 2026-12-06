import { Link } from 'react-router-dom';
import { useCart } from '../context/CartContext.jsx';
import { useEffect } from 'react';

export default function OrderSuccess() {
  const { clearCart } = useCart();
  useEffect(() => { clearCart?.(); }, [clearCart]);

  return (
    <div className="empty">
      <h1>Commande confirmée !</h1>
      <p>Merci pour votre commande. Tom Nook va préparer votre livraison.</p>
      <Link to="/" className="btn btn--primary">Continuer mes achats</Link>
    </div>
  );
}

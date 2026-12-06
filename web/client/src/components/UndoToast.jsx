import { useEffect } from 'react';
import { useCart } from '../context/CartContext.jsx';

export const UNDO_DELAY_MS = 6000;

export default function UndoToast() {
  const { lastUndo, undo, dismissUndo } = useCart();

  useEffect(() => {
    if (!lastUndo) return undefined;
    const t = setTimeout(dismissUndo, UNDO_DELAY_MS);
    return () => clearTimeout(t);
  }, [lastUndo, dismissUndo]);

  if (!lastUndo) return null;

  return (
    <div className="toast">
      <span>{lastUndo.message}</span>
      <button type="button" className="btn btn--ghost" onClick={undo}>
        Annuler
      </button>
      <button type="button" className="toast__close" onClick={dismissUndo} aria-label="Fermer la notification">
        ×
      </button>
    </div>
  );
}

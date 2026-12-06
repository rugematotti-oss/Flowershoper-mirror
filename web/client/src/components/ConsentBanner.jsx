import { useState } from 'react';
import { Link } from 'react-router-dom';
import useConsent from '../hooks/useConsent.js';

// Demandé à la première visite après la connexion ; rien n'est envoyé avant une réponse
export default function ConsentBanner() {
  const { consent, setConsent } = useConsent();
  const [choice, setChoice] = useState({ personalization: false, analytics: false });

  if (consent) return null;

  return (
    <section className="consent" aria-labelledby="consent-title">
      <h2 id="consent-title">Vos données, vos choix</h2>
      <p>
        Flowshopper peut enregistrer ce que vous faites dans la boutique. Rien n'est envoyé tant que vous
        n'avez pas choisi, et vous pourrez changer d'avis dans « Mes préférences ».
      </p>
      <fieldset>
        <legend className="visually-hidden">Consentements</legend>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={choice.personalization}
            onChange={(e) => setChoice((c) => ({ ...c, personalization: e.target.checked }))}
          />
          <span>
            <strong>Personnalisation</strong> — utiliser mes visites, recherches et paniers pour adapter mes
            suggestions. Sinon, je vois les produits populaires de l'île.
          </span>
        </label>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={choice.analytics}
            onChange={(e) => setChoice((c) => ({ ...c, analytics: e.target.checked }))}
          />
          <span>
            <strong>Statistiques d'usage</strong> — aider l'équipe Nook à savoir quelles fonctions de la boutique
            sont utilisées.
          </span>
        </label>
      </fieldset>
      <div className="consent__actions">
        <button type="button" className="btn btn--ghost" onClick={() => setConsent({ personalization: false, analytics: false })}>
          Tout refuser
        </button>
        <button type="button" className="btn btn--ghost" onClick={() => setConsent(choice)}>
          Enregistrer mes choix
        </button>
        <button type="button" className="btn btn--primary" onClick={() => setConsent({ personalization: true, analytics: true })}>
          Tout accepter
        </button>
      </div>
      <p className="hint">
        Détail des données : <Link to="/mes-donnees">Mes données</Link>.
      </p>
    </section>
  );
}

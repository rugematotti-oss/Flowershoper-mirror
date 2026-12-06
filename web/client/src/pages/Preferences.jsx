import { usePreferences, ALLERGENS } from '../context/PreferencesContext.jsx';

export default function Preferences() {
  const { prefs, update, toggleAllergen, reset } = usePreferences();

  return (
    <div className="prefs">
      <h1>Mes préférences</h1>
      <p className="hint">
        La boutique s'adapte uniquement à ce que vous choisissez ici. Ces réglages restent sur cet appareil.
      </p>

      <fieldset>
        <legend>Affichage</legend>
        <label htmlFor="text-size">Taille du texte</label>
        <select id="text-size" value={prefs.textSize} onChange={(e) => update({ textSize: e.target.value })}>
          <option value="normal">Normale</option>
          <option value="large">Grande</option>
          <option value="xlarge">Très grande</option>
        </select>
        <label className="checkbox">
          <input type="checkbox" checked={prefs.highContrast} onChange={(e) => update({ highContrast: e.target.checked })} />
          Contraste renforcé
        </label>
        <label className="checkbox">
          <input type="checkbox" checked={prefs.reduceMotion} onChange={(e) => update({ reduceMotion: e.target.checked })} />
          Réduire les animations
        </label>
        <label className="checkbox">
          <input type="checkbox" checked={prefs.simpleView} onChange={(e) => update({ simpleView: e.target.checked })} />
          Vue simplifiée (moins de suggestions à l'écran)
        </label>
      </fieldset>

      <fieldset>
        <legend>Allergènes à éviter</legend>
        <p className="hint">Les produits concernés sont signalés et retirés de vos suggestions.</p>
        <div className="chips">
          {ALLERGENS.map((a) => (
            <label key={a} className="chip">
              <input type="checkbox" checked={prefs.avoidAllergens.includes(a)} onChange={() => toggleAllergen(a)} />
              {a}
            </label>
          ))}
        </div>
      </fieldset>

      <button type="button" className="btn btn--ghost" onClick={reset}>
        Réinitialiser mes préférences
      </button>
    </div>
  );
}

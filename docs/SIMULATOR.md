# SIMULATOR.md — Simulateur de trafic

Le sujet n'impose pas de sections pour ce document : structure choisie par l'équipe.

## 1. Purpose

Le simulateur (`simulator/simulate.py`) fait passer de faux villageois sur le site et envoie leurs actions au serveur Web, comme le ferait le vrai site.

- **Pour le back-office :** il y a des sessions, des suggestions montrées, cliquées ou ignorées à afficher, sans attendre de vrais utilisateurs.
- **Pour l'équipe IA :** il sert de mock du site. Les événements ont exactement le format du contrat ([CONTRACT.md](../CONTRACT.md), section 4), on peut donc tester la réception des événements avant que le site soit prêt.
- **Pour la démo :** une graine (`--seed`) rejoue exactement les mêmes sessions.

## 2. Profiles

Les profils sont dans [`simulator/profiles.yaml`](../simulator/profiles.yaml). Chacun liste de **vrais villageois de l'historique** : leurs sessions rejouent leurs commandes passées.

| Profil | Villageois | Comportement |
|---|---|---|
| `tortimer` | V-0001, V-0012 | Sessions courtes (4 produits), suit souvent les suggestions (60 %), en ignore facilement (30 %), ne cherche pas. |
| `kk` | V-0015 (arachides), V-0026 (gluten, fruits à coque) | Cherche plutôt que de parcourir (70 %), allergies déclarées, refuse l'analytique. |
| `gulliver` | V-0019, V-0565 (les plus gros historiques) | Refait souvent son panier habituel en une action (80 %). |
| `resetti` | V-0014 (vegan), V-0016 (végétarien) | Pressé : 3 produits, suit presque toujours les suggestions, refuse l'analytique. |
| `explorer` | V-0018, V-0023, V-0559 | Longues sessions, cherche et compare, ignore des suggestions. |
| `newcomer` | V-1001 (absent de l'historique) | Nouveau villageois : parcourt les produits populaires (fonction `cold-start`). |
| `private` | V-0007 | Refuse la personnalisation : seuls ses événements d'analytique partent. |

Tortimer et K.K. reprennent les profils de CONTRACT.md (section 3) ; les autres couvrent les cas que l'IA doit gérer (gros historique, régimes, nouveau villageois, consentement refusé).

Paramètres d'un profil :

| Paramètre | Sens |
|---|---|
| `actions_per_session` | Nombre maximal de produits manipulés dans une session |
| `follows_suggestions` | Probabilité qu'un produit soit ajouté depuis une carte de suggestion |
| `dismisses_suggestions` | Probabilité qu'une suggestion soit ignorée avant de prendre le produit |
| `uses_search` | Probabilité que le produit soit trouvé par la recherche |
| `redoes_usual_cart` | Probabilité de refaire le panier habituel en une action (par session) |
| `consents` | Consentements donnés : `personalization`, `analytics` |

## 3. Generated events

Construction d'une session (`build_session`) :

1. On tire un profil (à tour de rôle) puis un de ses villageois.
2. **Villageois connu :** on tire une de ses commandes passées (`data/raw/flowshopper_orders.csv`), dans le désordre, limitée à `actions_per_session` produits, avec les vraies quantités.
   **Nouveau villageois :** on tire des produits parmi les 30 plus commandés de l'île.
3. Avec la probabilité `redoes_usual_cart` : `feature_used` (`redo_usual_cart`) puis un `cart_item_added` par produit (source `usual_cart`).
4. Sinon, pour chaque produit :
   - suggestion suivie : `suggestion_shown` → `suggestion_clicked` → `suggestion_added_to_cart` → `cart_item_added` (source `suggestion`) ;
   - sinon, éventuellement une suggestion ignorée : `suggestion_shown` → `suggestion_dismissed` ;
   - puis recherche (`feature_used` `search` + `search_performed`, requête tirée du nom du produit) ou catalogue, et `product_viewed` → `cart_item_added`.
5. Les événements dont le consentement n'est pas donné sont retirés, comme le ferait le site.

Chaque événement respecte [`contract/events.schema.json`](../contract/events.schema.json) : `event_id` (UUID), `session_id` (`sim-…`), `occurred_at` (UTC, croissant dans la session, 2 à 20 s entre deux actions), `consent`, `simulated`, `payload`. La fonction affichée sur une suggestion est l'une des fonctions du contrat (`usual`, `buy-again`, `for-you`, `popular`, `cold-start`).

Les événements sont envoyés **par lots de 50 au plus** (limite du schéma) en `POST {SIMULATOR_SERVER_URL}/api/events`, corps `{"events": [...]}`. Chaque lot est validé contre le schéma **avant** l'envoi : un lot hors contrat n'est jamais envoyé.

## 4. Simulated flag

Tous les événements du simulateur portent `"simulated": true` (le site envoie `false`). Leur `session_id` commence aussi par `sim-`.

Le serveur Web stocke ce champ avec l'événement ; le back-office peut ainsi afficher ou masquer les sessions simulées, et l'équipe IA peut les exclure de l'entraînement. Le simulateur ne fabrique jamais d'événement `"simulated": false`.

## 5. Launch

Installation (une fois) :

```bash
python3 -m venv simulator/.venv && simulator/.venv/bin/pip install -r simulator/requirements.txt
```

Voir les événements sans rien envoyer :

```bash
simulator/.venv/bin/python simulator/simulate.py --dry-run --sessions 3 --seed 1
```

Envoyer au serveur Web (lancé sur le port 3000) :

```bash
simulator/.venv/bin/python simulator/simulate.py --sessions 20
```

| Option | Variable d'environnement | Défaut | Sens |
|---|---|---|---|
| `--server-url` | `SIMULATOR_SERVER_URL` | `http://localhost:3000` | Serveur qui reçoit les lots |
| `--sessions` | `SIMULATOR_SESSIONS` | `10` | Nombre de sessions |
| `--data-dir` | `DATA_DIR` | `data/raw` | Dossier des CSV |
| `--profiles` | — | `simulator/profiles.yaml` | Fichier des profils |
| `--seed` | — | aléatoire | Rejouer exactement les mêmes sessions |
| `--dry-run` | — | non | Afficher les événements (une ligne JSON chacun) au lieu de les envoyer |

En fin de lancement, le simulateur affiche le nombre de sessions, d'événements et de lots réussis ou échoués. Un serveur injoignable ou en erreur ne le fait pas planter : le lot est compté comme échoué et la raison est affichée.

Tests :

```bash
simulator/.venv/bin/python -m pytest -q simulator/tests
```

## 6. Known limits

- **Pas de paiement :** le simulateur remplit des paniers mais ne passe pas de commande (pas d'appel Stripe) ; aucune nouvelle commande n'est créée dans l'historique.
- **Pas de lecture des vraies suggestions :** il n'appelle pas l'API IA ; les suggestions « montrées » sont les produits de la commande rejouée. Le taux de clic mesuré sur des sessions simulées ne dit donc rien de la qualité des modèles.
- **Comportement simplifié :** probabilités fixes par profil, pas de fatigue, pas de retrait du panier (`cart_item_removed`), recherches tirées du nom du produit, nombre de résultats aléatoire.
- **Horodatages :** les sessions démarrent au moment du lancement (une minute d'écart entre deux sessions) ; elles ne suivent pas le rythme réel de commande des villageois.
- **Dépendance :** l'envoi suppose que la route `POST /api/events` du serveur Web existe ; en attendant, utiliser `--dry-run`.

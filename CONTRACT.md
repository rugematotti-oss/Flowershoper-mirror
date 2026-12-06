# CONTRACT.md — Contrat d'interface Flowshopper

Contrat entre l'équipe Web (site, serveur, back-office) et l'équipe IA (système de recommandation).
La version « machine » du contrat est dans [`contract/`](contract/) : toute modification d'un de ces fichiers donne une nouvelle version de ce document et une entrée dans [DECISIONS.md](DECISIONS.md).

## 1. Version

- **Version actuelle :** 0.2 (brouillon, à valider par les deux équipes)
- **Date :** 06/12/2026
- **Fichiers associés :** [`contract/openapi.yaml`](contract/openapi.yaml), [`contract/events.schema.json`](contract/events.schema.json), [`contract/ws-messages.schema.json`](contract/ws-messages.schema.json)

## 2. Changelog

| Version | Date | Changement | Entrée DECISIONS.md |
|---|---|---|---|
| 0.1 | 24/11/2026 | Première version : identifiants, routes de l'API, enveloppe des événements, messages temps réel, mocks | « 24/11/2026 — Organisation du dépôt et stack technique » |
| 0.2 | 06/12/2026 | Section 6 : règle commune pour un champ allergènes vide, selon la catégorie (aucun changement de format, fichiers de `contract/` inchangés) | « 04/12/2026 — Règle commune pour les champs allergènes vides, selon la catégorie » |

## 3. User profiles

Profils visés par les deux équipes (au moins deux, à choisir ensemble en réunion). Proposition de départ :

| Profil | Besoins | Conséquences pour le site | Conséquences pour l'IA |
|---|---|---|---|
| Tortimer | Peu d'étapes, mots simples, comprendre pourquoi un produit est proposé, ignorer facilement | Gros boutons, bouton « Ignorer » sur chaque carte, parcours court | Raisons courtes et concrètes, peu de produits |
| K.K. | Tout au clavier, à l'écrit ; le site demande au lieu de deviner | Navigation clavier complète, préférences demandées explicitement | Seules les préférences déclarées sont utilisées |

À compléter : profils définitifs retenus par l'équipe et besoins détaillés.

## 4. Events sent by the site

Les événements sont envoyés **par lots** au serveur Web (`POST /api/events`), validés contre [`contract/events.schema.json`](contract/events.schema.json), puis transmis à l'API IA (`POST /events`) quand le consentement le permet. Aucun événement n'est envoyé avant le consentement correspondant.

### Enveloppe commune

```json
{
  "events": [
    {
      "event_id": "0b8f6a3e-2c1d-4c4b-9a55-5d7e2b0c1a10",
      "name": "product_viewed",
      "villager_id": "V-0042",
      "session_id": "s-20261124-0001",
      "occurred_at": "2026-11-24T10:15:00Z",
      "consent": "personalization",
      "simulated": false,
      "payload": { "product_id": "FS-0001" }
    }
  ]
}
```

- `simulated` vaut `true` pour les sessions du simulateur : elles sont filtrables dans le back-office.
- `consent` indique le consentement requis : `personalization` (alimente les recommandations) ou `analytics` (statistiques d'usage).

### Catalogue des événements (v0.1)

| Nom | Déclencheur | Payload | Consentement |
|---|---|---|---|
| `product_viewed` | Ouverture d'une fiche produit | `{ product_id }` | personalization |
| `search_performed` | Recherche validée | `{ query, result_count }` | personalization |
| `cart_item_added` | Ajout au panier | `{ product_id, quantity, source }` | personalization |
| `cart_item_removed` | Retrait du panier | `{ product_id, quantity }` | personalization |
| `suggestion_shown` | Une carte de suggestion est affichée | `{ feature, product_id, position }` | personalization |
| `suggestion_clicked` | Clic sur une suggestion | `{ feature, product_id, position }` | personalization |
| `suggestion_added_to_cart` | Ajout au panier depuis une suggestion | `{ feature, product_id }` | personalization |
| `suggestion_dismissed` | Bouton « Ignorer » | `{ feature, product_id }` | personalization |
| `feature_used` | Utilisation d'une fonction de la boutique | `{ feature_name }` | analytics |

`feature` ∈ `popular`, `usual`, `buy-again`, `similar`, `for-you`, `cold-start`, `search-rerank`.

À compléter : événement de commande payée (envoyé par le serveur après le webhook Stripe), événements de navigation pour l'analytique produit, taille maximale d'un lot.

## 5. Recommendation API

API servie par l'équipe IA sur le port **8000** (mock sur **8001**). Le navigateur ne l'appelle jamais directement : il passe par le serveur Web. Détail complet dans [`contract/openapi.yaml`](contract/openapi.yaml).

### Routes

| Fonction | Requête | Réponse |
|---|---|---|
| Populaires sur l'île | `GET /recommendations/popular?villager_id=&category=&k=` | Liste de produits |
| Vos habituels | `GET /recommendations/usual?villager_id=&k=` | Liste de produits |
| N'oubliez pas… | `GET /recommendations/buy-again?villager_id=&k=` | Liste de produits (peut être vide si confiance trop faible) |
| Produits similaires / Remplacer par… | `GET /recommendations/similar?product_id=&villager_id=&reason=similar\|out_of_stock\|allergen&k=` | Liste de produits |
| Choisi pour vous | `GET /recommendations/for-you?villager_id=&k=` | Liste de produits |
| Nouveau villageois | `GET /recommendations/cold-start?villager_id=&k=` | Liste de produits |
| Réordonnancement de la recherche | `POST /search/rerank` `{ villager_id, product_ids[] }` | `{ villager_id, product_ids[] }` réordonnés |

`k` vaut 5 par défaut (listes courtes), au maximum 20.

### Réponse commune

```json
{
  "feature": "usual",
  "villager_id": "V-0042",
  "items": [
    { "product_id": "FS-0013", "score": 0.95, "reason": "Dans 8 de vos 10 dernières commandes" }
  ],
  "model_version": "0.1.0"
}
```

Chaque produit a une **raison** courte, affichée telle quelle au villageois. Le filtre allergènes et régimes est appliqué en dernier par l'IA : un produit contenant un allergène déclaré n'est jamais renvoyé.

### Erreurs

Format : `{ "error": { "code": "...", "message": "..." } }`.

| Code | HTTP | Raison |
|---|---|---|
| `INVALID_REQUEST` | 422 | Paramètre manquant ou mal formé |
| `UNKNOWN_VILLAGER` | 404 | Villageois inconnu du service |
| `UNKNOWN_PRODUCT` | 404 | Produit inconnu du catalogue |
| `NOT_ENOUGH_HISTORY` | 409 | Pas assez de commandes pour cette fonction |
| `MODEL_NOT_LOADED` | 503 | Modèles pas encore chargés |
| `NOT_IMPLEMENTED` | 501 | Route pas encore codée (squelette) |

### Temps de réponse attendu

À compléter : objectif chiffré par route. Le serveur Web coupe l'appel après `AI_TIMEOUT_MS` (800 ms par défaut) et affiche alors la boutique sans suggestions.

## 6. Villager data

- **Identifiants :** les villageois de l'historique fourni gardent leur identifiant `V-0001` à `V-1000` (`data/raw/flowshopper_users.csv`). Les produits gardent leur identifiant `FS-0001` à `FS-0896` (`data/raw/flowshopper_catalog.csv`). Les deux équipes utilisent exactement ces identifiants.
- **Nouveau villageois :** à compléter (proposition : le serveur attribue l'identifiant suivant, `V-1001`, puis l'annonce à l'IA via ses préférences).
- **Préférences déclarées :** `PUT /villagers/{villager_id}/preferences` avec `{ diets[], allergens[], favorite_categories[] }`. Valeurs présentes dans les données : régimes `vegan`, `vegetarian`, `gluten_free` ; allergènes `gluten`, `milk`, `eggs`, `nuts`, `peanuts`, `soy`, `fish`, `crustaceans`, `molluscs`, `sesame`, `celery`, `mustard`, `sulphites`. Seul ce que le villageois déclare est envoyé, jamais ce que le site pourrait deviner.
- **Stock en direct :** `POST /stock` avec `{ product_id, stock }` ; `stock = 0` signale une rupture à l'IA.
- **Effacement :** `DELETE /villagers/{villager_id}` efface le villageois et ses événements côté IA (appelé depuis la page « Mes données »).
- **Champ allergènes vide dans le catalogue** (règle d'équipe du 04/12, appliquée par `ai/flowshopper_ai/safety.py`) :
  - Food, Beverages, Baby : vide = inconnu = **exclu** pour un villageois qui a déclaré une allergie ;
  - Household, Personal Care, Pet : vide = ne s'applique pas = **autorisé** ;
  - dans toutes les catégories, un produit qui contient un allergène déclaré est toujours exclu ; une catégorie inconnue est traitée comme comestible.

  Toutes les routes de recommandation appliquent `filter_safe()` en dernier. Le site peut afficher « allergènes non renseignés » sur la fiche d'un produit comestible au champ vide.

À compléter : envoi des commandes payées à l'IA.

## 7. Real-time messages

Socket.IO sur le serveur Web (port **3000**, même origine que l'API du site). Formats dans [`contract/ws-messages.schema.json`](contract/ws-messages.schema.json).

| Message | Sens | Salle | Contenu |
|---|---|---|---|
| `server:hello` | serveur → client | — | `{ connectedAt }` à la connexion |
| `stock:updated` | serveur → client | tous | `{ product_id, stock, out_of_stock }` |
| `suggestions:refresh` | serveur → client | `villager:<id>` | `{ villager_id, features[] }` |
| `backoffice:sales` | serveur → client | `backoffice` | `{ order_id, total_bells, at }` |
| `backoffice:events` | serveur → client | `backoffice` | `{ accepted, rejected, failed, at }` |

**Reconnexion :** reconnexion automatique de Socket.IO ; à la reconnexion, le client rejoint à nouveau ses salles et recharge l'état courant par HTTP.

À compléter : authentification des salles `backoffice`, fréquence maximale des messages.

## 8. Mocks

| Mock | Où | Port | Rôle |
|---|---|---|---|
| Mock de l'API IA | [`mocks/ai-api/`](mocks/ai-api/) | 8001 | Réponses fixes au format de la section 5, pour que le Web avance sans l'IA. `?simulate_error=CODE` et `?delay_ms=N` permettent de tester les erreurs et le délai dépassé. |
| Simulateur de trafic | [`simulator/`](simulator/) | — | Faux villageois qui envoient des événements marqués `simulated: true` ; sert de mock du site pour l'équipe IA. |

**Rester aligné :** les tests du mock (`mocks/ai-api/tests/`) vérifient le format des réponses ; à chaque nouvelle version du contrat, le mock et le simulateur sont mis à jour dans la même pull request.

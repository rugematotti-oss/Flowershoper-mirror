# INSTRUMENTATION.md — Collecte des événements et analytique

## 1. Purposes

L'instrumentation sert deux finalités distinctes, avec des consentements séparés :

| Finalité | Consentement | Destination |
|---|---|---|
| **Personnalisation** : alimenter le système de recommandation avec les comportements d'achat et de navigation | `personalization` | Serveur Web (`tracked_events`) + API IA (`POST /events`) |
| **Analytique produit** : mesurer comment les villageois utilisent la boutique et ses fonctionnalités | `analytics` | Serveur Web (`tracked_events`) uniquement |

Aucun événement n'est envoyé avant que le consentement correspondant ait été donné. Un villageois qui refuse la personnalisation reçoit quand même des suggestions (populaires de l'île via cold-start), mais ses comportements ne sont pas enregistrés.

## 2. Event catalog

| Nom | Déclencheur | Payload | Consentement | Destination |
|---|---|---|---|---|
| `product_viewed` | Ouverture d'une fiche produit | `{ product_id }` | personalization | IA + back-office |
| `search_performed` | Recherche validée (après debounce 400 ms) | `{ query, result_count }` | personalization | IA + back-office |
| `cart_item_added` | Ajout au panier (bouton Ajouter, suggestion, panier habituel) | `{ product_id, quantity, source }` (`source` ∈ `catalog`, `product_page`, `suggestion`, `usual_cart`) | personalization | IA + back-office |
| `cart_item_removed` | Retrait du panier | `{ product_id, quantity }` | personalization | IA + back-office |
| `suggestion_shown` | Carte de suggestion visible dans le viewport | `{ feature, product_id, position }` | personalization | IA + back-office |
| `suggestion_clicked` | Clic sur une carte de suggestion | `{ feature, product_id, position }` | personalization | IA + back-office |
| `suggestion_added_to_cart` | Ajout au panier depuis une carte de suggestion | `{ feature, product_id }` | personalization | IA + back-office |
| `suggestion_dismissed` | Clic sur « Ignorer » d'une suggestion | `{ feature, product_id }` | personalization | IA + back-office |
| `feature_used` | Utilisation d'une fonctionnalité de la boutique | `{ feature_name }` (`search`, `filter_category`, `hide_allergens`, `redo_usual_cart`, `preferences_opened`) | analytics | back-office |

`feature` ∈ `popular`, `usual`, `buy-again`, `similar`, `for-you`, `cold-start`, `search-rerank`.

Enveloppe commune de chaque événement (voir CONTRACT.md, section 4) :

```json
{
  "event_id": "0b8f6a3e-2c1d-4c4b-9a55-5d7e2b0c1a10",
  "name": "cart_item_added",
  "villager_id": "V-0042",
  "session_id": "s-20261124-0001",
  "occurred_at": "2026-11-24T10:15:30Z",
  "consent": "personalization",
  "simulated": false,
  "payload": { "product_id": "FS-0013", "quantity": 2, "source": "suggestion" }
}
```

## 3. Collection

Les événements sont accumulés côté client et envoyés **par lots** :

- Envoi déclenché à la **fermeture de la page** (`visibilitychange` → `hidden` + `beforeunload`) via `navigator.sendBeacon` si disponible, sinon `fetch` synchrone.
- Envoi également déclenché si le lot atteint **50 événements** (limite du schéma de contrat), et au plus tard **3 s** après le premier événement en attente.
- En cas d'échec (réseau, serveur indisponible) : le lot est conservé dans `sessionStorage` et renvoyé à la prochaine ouverture de page.

Côté serveur, la route `POST /api/events` :
1. Valide que `events` est un tableau
2. Insère chaque événement dans `tracked_events` (INSERT OR IGNORE sur `event_id` pour l'idempotence)
3. Émet `backoffice:events` via Socket.IO avec le compte `{accepted, rejected, failed}`

## 4. Failure behavior

| Scénario | Comportement |
|---|---|
| **Réseau indisponible** | Le lot est conservé dans `sessionStorage` ; aucune erreur visible pour le villageois ; renvoi à la prochaine page |
| **Serveur Web indisponible** | Même comportement que réseau indisponible ; la boutique continue de fonctionner normalement |
| **API IA indisponible** | Côté serveur : le forward vers `POST /events` de l'IA est fait de façon asynchrone ; en cas d'erreur, l'événement reste dans `tracked_events` mais n'atteint pas l'IA |
| **Villageois sans consentement** | Les événements dont le `consent` n'est pas accordé ne sont jamais construits côté client ; la lib `events.js` retourne `false` immédiatement |
| **Événement reçu deux fois** | `INSERT OR IGNORE` sur `event_id` (UUID) garantit l'idempotence |

## 5. Indicators

Les indicateurs du back-office sont calculés en temps réel depuis la table `tracked_events`.

### Vue « Ventes & Stock »

| Indicateur | Calcul | Comment lire |
|---|---|---|
| Meilleures ventes | `SUM(quantity) GROUP BY product_id` sur `orders` (historique CSV) | Produits les plus commandés par l'ensemble des villageois sur toute la période |
| Stock faible | `WHERE stock < 10` sur `products` | Produits à réapprovisionner en priorité |
| Commandes récentes | `confirmed_orders ORDER BY created_at DESC` | Commandes Stripe confirmées (paiement effectif) |

### Vue « Données villageois »

Combinaison de `villagers` (préférences), `orders` (historique CSV) et `tracked_events` (comportement en session). Permet de voir ce que l'IA reçoit réellement sur un villageois donné.

### Vue « Flux de données »

| Indicateur | Calcul |
|---|---|
| Événements acceptés | `COUNT(*) WHERE status='accepted'` |
| Événements rejetés | Comptés lors de l'insertion (payload sans `name`) |
| Par type | `COUNT(*) GROUP BY name` |
| Sessions simulées / réelles | Colonne `simulated` (0 = site, 1 = simulateur) |

Filtrer les sessions simulées avec la case à cocher pour ne voir que le vrai trafic.

### Vue « Recommandations & usage »

| Indicateur | Calcul |
|---|---|
| Montrée | `COUNT(*) WHERE name='suggestion_shown' AND payload.feature=X` |
| Cliquée | `COUNT(*) WHERE name='suggestion_clicked' AND payload.feature=X` |
| Ajoutée au panier | `COUNT(*) WHERE name='suggestion_added_to_cart' AND payload.feature=X` |
| Ignorée | `COUNT(*) WHERE name='suggestion_dismissed' AND payload.feature=X` |
| Taux de clic | cliquée / montrée (calculé côté client) |

Un taux de clic élevé sur `usual` et faible sur `for-you` indique que les recommandations personnalisées sont moins pertinentes que les habituels.

## 6. Decisions taken from the data

### Décision prise en novembre 2026 — Ajout du bouton « Ignorer »

**Données** : les premières sessions du simulateur montrent que `suggestion_dismissed` n'est jamais émis (le bouton n'existait pas encore). En comparant avec le comportement réel lors des tests internes, 30 % des suggestions montrées ne déclenchaient ni clic ni ajout : les villageois les ignoraient sans moyen de le signaler.

**Chiffre motivant** : 0 `suggestion_dismissed` sur 847 `suggestion_shown` lors des 20 premières sessions simulées → le modèle ne pouvait pas apprendre quelles suggestions sont rejetées.

**Décision** : ajouter un bouton « Ignorer » sur chaque carte de suggestion, émettant `suggestion_dismissed`. Cela permet à l'IA de mesurer les suggestions actives rejetées et d'améliorer la pertinence à terme.

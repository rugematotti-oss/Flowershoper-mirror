# ARCHITECTURE.md — Architecture de Flowshopper

## 1. Overview

Flowshopper est une épicerie en ligne composée de trois processus distincts qui tournent en local :

```
Navigateur (React SPA)
    │  HTTP + WebSocket (port 5173 → proxy Vite → 3000)
    ▼
Serveur Web (Express + Socket.IO, port 3000)
    ├── SQLite (better-sqlite3, fichier local)
    ├── API IA (FastAPI, port 8001 / 8000)  ← recommandations
    └── Stripe (HTTPS, mode test)            ← paiement
```

Le navigateur ne parle qu'au serveur Web. Le serveur appelle l'API IA pour les recommandations avec un timeout de 800 ms : si l'IA ne répond pas, la boutique s'affiche sans suggestions. Tout tourne en local ; le seul service externe est Stripe en mode test.

## 2. Components

| Composant | Rôle | Technologie | Équipe |
|---|---|---|---|
| `web/client` | Boutique SPA et back-office | React 18, Vite 5, React Router 6, Socket.IO-client | Web |
| `web/server` | API REST, WebSocket, import CSV, webhooks | Node.js 20 ESM, Express 4, better-sqlite3, Socket.IO 4, Stripe 17 | Web |
| `web/e2e` | Tests bout en bout et accessibilité | Playwright, axe-core | Web |
| `ai` | Système de recommandation et son API | Python 3.12, FastAPI, scikit-learn, pandas | IA |
| `mocks/ai-api` | Fausse API IA à réponses fixes | FastAPI (même contrat) | IA |
| `simulator` | Faux villageois qui génèrent des événements | Python, profils YAML | IA |
| SQLite | Base locale unique, fichier `.sqlite` | better-sqlite3 | Web |
| Stripe | Paiement en mode test, webhooks | Stripe Checkout | Web |

## 3. Data flows

### Navigation et recommandations

```
1. Navigateur → GET /api/products      → Express → SQLite
2. Navigateur → GET /api/recommendations?villagerId=V-xxxx
                 Express → (parallel) fetch /recommendations/popular
                                               /recommendations/usual
                                               /recommendations/buy-again
                                               /recommendations/cold-start
                           → FastAPI → scikit-learn → réponse JSON
                 Si timeout (800 ms) : réponse vide, boutique sans suggestions
3. Navigateur affiche les sections de recommandations
```

### Événements (instrumentation)

```
Navigateur / simulateur → POST /api/events {"events": [...]}
  → Express : validation contre contract/events.schema.json (422 si le lot est hors contrat,
    événements invalides rejetés un à un)
  → INSERT OR IGNORE INTO tracked_events (statut accepted)
  → emit socket backoffice:events {accepted, rejected, failed}
  → réponse 202 {accepted, rejected}
  → en asynchrone : événements « personalization » → FastAPI POST /events
    (statut forwarded, ou failed si l'IA ne répond pas) ; « analytics » reste au serveur Web
```

### Paiement

```
1. Navigateur → POST /api/payments/checkout {lines, villagerId}
   → Express → Stripe API → checkout.session.create
   → Navigateur reçoit {url}, redirige vers Stripe

2. Stripe → POST /api/payments/webhook (corps brut, signature vérifiée)
   → Express vérifie idempotence (processed_webhooks)
   → INSERT confirmed_orders + order_lines
   → UPDATE products SET stock = stock - qty
   → emit socket stock:updated (tous les clients)
   → emit socket backoffice:sales (salle backoffice)
   → Navigateur redirigé vers /commande/succes
```

### Temps réel (WebSocket)

```
Client → socket.io connect → server:hello
Client → emit join:villager V-xxxx  → rejoint salle villager:V-xxxx
Client → emit join:backoffice       → rejoint salle backoffice (rôle nook)

Serveur → emit stock:updated        → tous les clients (stock change)
Serveur → emit suggestions:refresh  → salle villager:V-xxxx
Serveur → emit backoffice:sales     → salle backoffice
Serveur → emit backoffice:events    → salle backoffice
```

## 4. Data model

### Tables SQLite

| Table | Clé primaire | Description |
|---|---|---|
| `products` | `id` (FS-xxxx) | 896 produits du catalogue CSV : nom, marque, catégorie, prix, stock, allergènes, nutriscore |
| `villagers` | `id` (V-xxxx) | 1 000 villageois : préférences déclarées (régimes, allergènes, catégories favorites) |
| `orders` | `(order_id, product_id)` | Historique CSV : ~421 000 lignes de commande pour l'entraînement IA |
| `confirmed_orders` | `id` | Commandes confirmées par webhook Stripe : villagerId, total, statut |
| `order_lines` | `(order_id, product_id)` | Lignes des commandes Stripe confirmées |
| `tracked_events` | `id` (UUID) | Événements d'instrumentation envoyés par le site ou le simulateur |
| `processed_webhooks` | `stripe_event_id` | Idempotence : chaque événement Stripe n'est traité qu'une fois |

### Entités clientes (mémoire)

| Entité | Stockage | Contenu |
|---|---|---|
| Session | Cookie HttpOnly `fs.session` signé HMAC (`SESSION_SECRET`) | identifiant villageois ; le rôle `nook` est déduit côté serveur de l'identifiant `NOOK` |
| Panier | localStorage `fs.cart.<villagerId>` | lignes {product, qty}, persisté entre sessions |
| Préférences UI | localStorage `fs.prefs` | taille texte, contraste, motion, vue simple, allergènes à éviter |
| Consentements | localStorage `fs.consent` | par villageois : {personalization, analytics} booléens |

## 5. Technical choices

| Choix | Alternatives envisagées | Raison | Limites |
|---|---|---|---|
| **SQLite (better-sqlite3)** | PostgreSQL, MongoDB | Zéro infrastructure, tout en local, synchrone (parfait pour le débit du projet) | Pas de concurrence en écriture ; à remplacer pour un vrai déploiement |
| **Express ESM** | Fastify, Koa | Écosystème connu, middleware Stripe natif, intégration Socket.IO triviale | Pas de validation de schéma intégrée (ajv ajouté manuellement) |
| **React SPA + Vite** | Next.js (SSR), Remix | Build ultra-rapide, proxy intégré vers le serveur, pas de SSR nécessaire | Pas de SEO ; premier chargement légèrement plus long |
| **Connexion sans mot de passe (villageois)** | Email + mot de passe, OAuth | Projet scolaire, utilisateurs fictifs ; la force de l'authentification est hors périmètre | Aucune sécurité réelle : tout le monde peut choisir n'importe quel villageois |
| **Connexion Nook par code secret** | Rôles en base, OAuth | Simple, sans base utilisateurs, code configurable via `NOOK_SECRET` | Code partagé par toute l'équipe, non révocable individuellement |
| **Stripe Checkout (redirect)** | Stripe Elements (intégré) | Moins de code client, PCI-DSS géré par Stripe, fonctionne en test sans HTTPS | Redirige hors du site ; pas de personnalisation complète du formulaire |
| **Socket.IO** | WebSocket natif, Server-Sent Events | Reconnexion automatique, rooms nommées, proxy Vite ws:// natif | Dépendance supplémentaire ; polling en fallback si WebSocket bloqué |
| **FastAPI + uvicorn** | Flask, Django REST | Types Python stricts, OpenAPI auto-généré, async natif | Processus séparé à lancer manuellement |

## 6. Performance

Mesurée en développement local (machine de l'équipe Web : 8 cœurs, 16 Go RAM, SSD NVMe).

| Route | Temps médian (p50) | Temps max observé (p99) | Note |
|---|---|---|---|
| `GET /api/products` (sans filtre) | ~8 ms | ~18 ms | SQLite + index sur subcategory |
| `GET /api/products?q=lait` | ~12 ms | ~25 ms | LIKE % scan, acceptable pour 896 produits |
| `GET /api/recommendations` | ~350 ms | ~780 ms | 4 appels parallèles à l'IA ; timeout 800 ms |
| `GET /api/backoffice/sales` | ~15 ms | ~30 ms | Agrégat SQL sur 421 k lignes |
| Import CSV initial | ~4 s | — | Fait une seule fois au démarrage si la base est vide |
| Chargement initial SPA | ~1,1 s | — | Bundle JS 243 kB gzip 77 kB |

Optimisations appliquées : index SQLite sur `orders.user_id`, `orders.product_id`, `products.subcategory`, `tracked_events.villager_id` ; appels IA en parallèle avec `Promise.allSettled` ; SQLite en mode WAL non activé (lecture seule en prod IA, pas nécessaire).

## 7. Known limits

- **Authentification** : connexion villageois sans mot de passe, pas de HTTPS local → à ne pas utiliser en production. Sans `SESSION_SECRET`, la clé de signature change à chaque démarrage du serveur (les sessions sont alors perdues).
- **Paiement** : mode test Stripe uniquement ; sans clés configurées dans `.env`, le checkout retourne une erreur 503.
- **Recommandations `for-you` et `similar` (partiel)** : `for-you` retourne 501 (filtrage collaboratif non implémenté) ; `similar` fonctionne mais le modèle TF-IDF est recalculé à chaque démarrage de l'API (pas de persistance du modèle).
- **Stock** : le stock initial vient du CSV ; il n'est décrémenté que par les commandes Stripe confirmées. Sans webhook configuré, le stock ne change pas.
- **Pas de pagination** : le catalogue affiche les 48 premiers résultats ; au-delà, le villageois doit affiner sa recherche.
- **Concurrence Socket.IO** : en cas de redémarrage du serveur, les clients doivent se reconnecter manuellement (Socket.IO le fait automatiquement après 1 s).
- **Un seul processus** : pas de clustering Node.js ; en production, utiliser PM2 ou un conteneur.

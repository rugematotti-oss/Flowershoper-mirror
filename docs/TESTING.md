# TESTING.md — Stratégie de tests

## 1. Strategy

Les tests sont répartis en quatre niveaux distincts :

| Niveau | Périmètre | Outil | Objectif |
|---|---|---|---|
| **Unitaire** | Fonctions isolées : filtrage sûr, similarité TF-IDF, utilitaires | Vitest (web), pytest (IA) | Vérifier que chaque unité se comporte correctement dans les cas nominaux et aux limites |
| **Intégration API** | Routes Express et FastAPI, avec la vraie SQLite et le vrai modèle IA | Vitest + supertest (web), pytest + httpx (IA) | Vérifier la conformité au contrat d'interface (codes HTTP, schémas JSON) |
| **Bout en bout** | Parcours utilisateur complets depuis le navigateur | Playwright | Vérifier que la boutique fonctionne de bout en bout sur desktop et mobile |
| **Accessibilité** | Violations WCAG 2.1 AA automatiquement détectables | axe-core via Playwright | Bloquer toute régression d'accessibilité en CI |

L'IA est testée de façon indépendante du reste : ses tests (pytest) n'ont pas besoin du serveur Node.js pour tourner.

## 2. Unit tests

### Client (Vitest, `web/client`)

| Fichier testé | Ce qui est couvert |
|---|---|
| Composants React (Cart, ProductCard, RecommendationSection) | Rendu, interactions, émission des événements de tracking |
| `lib/events.js` | Construction de l'enveloppe d'événement, respect du consentement |
| `context/CartContext` | add, remove, clear, persistance localStorage |
| `context/SessionContext` | login, logout, signInNook, role dans l'état |
| `lib/socket.js` | connectSocket, disconnectSocket, getSocket |

### Serveur (Vitest + supertest, `web/server`)

| Fichier testé | Ce qui est couvert |
|---|---|
| `routes/products.js` | GET /api/products (sans filtre, avec q=, avec category=, allergens=hide) |
| `routes/villagers.js` | GET /api/villagers/:id, mapping nom Animal Crossing |
| `routes/session.js` | POST /api/session, POST /api/session/nook, DELETE /api/session |
| `routes/events.js` | POST /api/events (batch), idempotence (event_id dupliqué) |
| `routes/backoffice.js` | 4 vues, 403 si rôle villager |
| `routes/mydata.js` | GET /api/mydata, DELETE /api/mydata (requires session) |
| `db/villager-names.js` | getVillagerName(V-0001) → Sprinkle, getVillagerName(V-9999) → fallback |

### IA (pytest, `ai`)

| Fichier testé | Ce qui est couvert |
|---|---|
| `recommenders/safe_filter.py` | filter_safe retire bien les produits avec allergènes exclus |
| `recommenders/similar.py` | fit_similarity + similar_reason |
| `recommenders/popular.py` | recommend_popular : ordre décroissant par fréquence |
| `api/routes.py` | 11 routes : codes HTTP, schémas JSON, NOT_IMPLEMENTED, validation |

## 3. End-to-end tests

Tous les tests Playwright se trouvent dans `web/e2e/`. Ils tournent sur deux profils :

| Profil | Pourquoi |
|---|---|
| **Desktop Chrome** (1280×720) | Parcours principal sur grand écran |
| **Pixel 7** (412×915) | Vérification mobile : bottom nav, layouts compacts |

| Fichier de test | Parcours couvert |
|---|---|
| `home.spec.js` | Chargement de la page de connexion ; axe-core sur desktop et mobile |
| `shop.spec.js` | Connexion → boutique → recherche → fiche produit → ajout panier → panier → retrait |
| `recommendations.spec.js` | Connexion → boutique → suggestions visibles → clic sur Ignorer |
| `accessibility.spec.js` | axe-core sur chaque page principale après connexion |

Les tests e2e utilisent la **fausse API IA** (`mocks/ai-api`) montée au port 8001, configurée via `VITE_AI_URL` dans le `.env.test`. Cela évite une dépendance à scikit-learn dans la CI web.

## 4. Accessibility checks

### Vérifications automatiques (CI)

axe-core est injecté via `@axe-core/playwright` dans chaque test Playwright. Il s'exécute **après** le rendu complet de la page et lève une assertion si au moins une violation de niveau A ou AA est détectée.

Pages couvertes par axe-core en CI :

- Page de connexion (`/`)
- Boutique (`/boutique` après connexion)
- Fiche produit
- Panier
- Page « Mes données »

### Vérifications manuelles

| Test | Outil | Fréquence | Résultats connus |
|---|---|---|---|
| Navigation clavier Tab/Shift-Tab | Clavier seul sur Firefox | Avant chaque PR | Toutes les pages navigables au clavier |
| Lecture de la boutique | NVDA 2024.4 + Firefox | Avant chaque sprint | Annonces panier et suggestions correctes |
| Zoom à 200 % | Chrome DevTools | À chaque modification CSS | Aucun contenu rogné observé |

## 5. Coverage

Seuil configuré dans `vitest.config.js` (web) et `pytest.ini` (IA) : **60 % minimum** (lignes).

Ce seuil reflète une couverture de code raisonnable pour un projet en cours de développement : il bloque les régressions majeures sans imposer une couverture exhaustive sur du code UI difficile à tester automatiquement.

| Zone | Couverture estimée | Note |
|---|---|---|
| Routes Express (serveur) | ~75 % | Bien couvert par supertest |
| Recommenders (IA) | ~80 % | Tests unitaires directs |
| Routes FastAPI | ~70 % | Couvert par `test_api.py` |
| Composants React (client) | ~50 % | Parties les moins couvertes |
| Pages React (Backoffice, MyData) | ~40 % | Tests Playwright compensent |

La partie la moins couverte par les tests automatiques est l'UI React (pages et composants complexes) ; les tests Playwright e2e compensent partiellement cette faiblesse.

Pour voir le rapport de couverture :

```bash
# Web (client + server)
npm run coverage --prefix web/server
npm run coverage --prefix web/client
# IA
cd ai && python -m pytest --cov=flowshopper_ai --cov-report=html
```

## 6. Continuous integration

Deux workflows GitHub Actions, déclenchés sur chaque push et pull request :

### `web-ci.yml`

| Étape | Commande | Bloque la fusion si |
|---|---|---|
| Install | `npm ci` (server + client + e2e) | Échec d'installation |
| Lint | `npm run lint --prefix web/client` | Erreurs ESLint |
| Unit tests (server) | `npm test --prefix web/server` | Échec ou couverture < 60 % |
| Unit tests (client) | `npm test --prefix web/client` | Idem |
| E2E + axe | `npm test --prefix web/e2e` | Toute violation axe A/AA ou tout test Playwright |
| Build | `npm run build --prefix web/client` | Build Vite échoue |

### `ai-ci.yml`

| Étape | Commande | Bloque la fusion si |
|---|---|---|
| Setup Python | `pip install -r requirements.txt` | Dépendance manquante |
| Lint | `ruff check ai/` | Erreurs Ruff |
| Tests + couverture | `pytest --cov=flowshopper_ai --cov-fail-under=60` | Échec test ou couverture < 60 % |

La CI utilise la fausse API IA pour les tests e2e web afin de découpler les deux workflows.

## 7. Manual checks

### Sur téléphone réel

| Appareil | OS | Navigateur | Parcours | Résultat |
|---|---|---|---|---|
| iPhone 14 | iOS 17 | Safari | Connexion → boutique → panier → paiement Stripe | Navigation fluide, mise en page correcte |
| Samsung Galaxy S22 | Android 14 | Chrome | Connexion → recherche → fiche produit → panier | BottomNav visible, suggestions scrollables |

Les tests sur téléphone réel sont effectués manuellement avant chaque livraison importante. Ils vérifient en particulier :
- La navigation bottom-nav (elle est masquée pour le rôle Nook)
- Le comportement du défilement horizontal sur les suggestions
- La saisie du code Nook sur clavier mobile

### Avec lecteur d'écran

| Lecteur | Parcours testé | Fréquence | Résultat |
|---|---|---|---|
| NVDA 2024.4 / Firefox | Connexion → boutique → ajout panier → lecture annonce | Avant livraison | Annonce « X ajouté au panier » entendue correctement |
| VoiceOver / Safari | Sélection d'un villageois sur la page de connexion | Avant livraison | Nom + espèce annoncés |

## 8. Running the tests

```bash
# Tests unitaires serveur Node.js (Vitest + supertest)
npm test --prefix web/server

# Tests unitaires client React (Vitest)
npm test --prefix web/client

# Tests bout en bout + axe-core (Playwright)
# Nécessite le serveur et la fausse API IA en cours d'exécution
npm test --prefix web/e2e

# Tests IA (pytest)
cd ai && python -m pytest

# Tests IA avec couverture
cd ai && python -m pytest --cov=flowshopper_ai --cov-report=term-missing

# Tout en une fois (depuis la racine)
npm run test:all
```

Pour lancer les tests e2e en mode UI (Playwright Test UI) :

```bash
npx playwright test --ui --config web/e2e/playwright.config.js
```

Pour lancer uniquement les tests axe-core :

```bash
npx playwright test accessibility.spec.js --config web/e2e/playwright.config.js
```

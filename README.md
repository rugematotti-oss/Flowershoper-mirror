# Flowshopper

L'épicerie en ligne de l'île de Tom Nook : une boutique qui connaît ses villageois et leur propose les quelques produits qui comptent pour eux.

## 1. Presentation

Ce dépôt contient **tout le produit intégré**, développé par l'équipe IA et l'équipe Web :

| Dossier | Contenu | Équipe |
|---|---|---|
| [`web/client`](web/client) | Boutique et back-office (React + Vite), ordinateur et téléphone | Web |
| [`web/server`](web/server) | Serveur Web (Node.js + Express + SQLite + Socket.IO + Stripe) | Web |
| [`web/e2e`](web/e2e) | Tests de bout en bout Playwright (ordinateur et téléphone) + axe | Web |
| [`ai`](ai) | Système de recommandation (Python, scikit-learn) et son API FastAPI | IA |
| [`mocks/ai-api`](mocks/ai-api) | Fausse API IA à réponses fixes, pour développer le site sans l'IA | IA |
| [`simulator`](simulator) | Simulateur de trafic : faux villageois qui envoient des événements « simulés » | IA |
| [`contract`](contract) | Version « machine » du contrat d'interface (OpenAPI, schémas JSON) | Les deux |
| [`data/raw`](data/raw) | Les 3 CSV fournis (catalogue, commandes, villageois), jamais modifiés à la main | — |
| [`docs`](docs) | Documentation imposée par le sujet | Les deux |

Le navigateur parle uniquement au serveur Web. Le serveur appelle l'API IA pour les recommandations et continue de fonctionner sans suggestions si elle ne répond pas. Tout tourne en local ; le seul service externe est Stripe en mode test.

## 2. Prerequisites

| Outil | Version | Utilisation |
|---|---|---|
| Git | 2.40+ | Récupérer le dépôt |
| Python | 3.11+ (testé en 3.12), avec `venv` (`sudo apt install python3-venv` sur Ubuntu) | IA, mock, simulateur |
| Node.js | 20 LTS+ (avec npm 10+) | Site, serveur, tests e2e |
| Docker + Docker Compose | Docker 24+, Compose 2.24+ | Lancer tout le projet en une commande (facultatif) |
| Stripe CLI | 1.19+ | Recevoir les webhooks Stripe en local |

Machine minimale : 4 cœurs, 8 Go de RAM, 5 Go d'espace disque libre (dépendances, navigateur de test et modèles). Linux, macOS ou Windows avec WSL 2.

## 3. Installation

Depuis un clone neuf, à la racine du dépôt :

```bash
git clone git@github.com:EpitechBachelorPromo2028/B-SPE-313-PAR-3-1-flowshopper-8.git
cd B-SPE-313-PAR-3-1-flowshopper-8
cp .env.example .env
```

Partie IA, mock et simulateur (un environnement virtuel chacun) :

```bash
python3 -m venv ai/.venv && ai/.venv/bin/pip install -r ai/requirements.txt
python3 -m venv mocks/ai-api/.venv && mocks/ai-api/.venv/bin/pip install -r mocks/ai-api/requirements.txt
python3 -m venv simulator/.venv && simulator/.venv/bin/pip install -r simulator/requirements.txt
```

Partie Web (dépendances installées à partir des lockfiles) :

```bash
npm ci --prefix web/client
npm ci --prefix web/server
npm ci --prefix web/e2e && (cd web/e2e && npx playwright install chromium)
```

Sur une machine Linux neuve, Playwright peut demander des bibliothèques système : `cd web/e2e && npx playwright install --with-deps chromium` (demande `sudo`).

**Obtenir les modèles.** Les modèles ne sont pas dans Git : ils sont générés dans `ai/models/` à partir des CSV de `data/raw/` :

```bash
cd ai && .venv/bin/python -m scripts.train_all
```

**Base du magasin.** L'import des CSV dans SQLite se lance avec `npm run db:import --prefix web/server` (squelette pour l'instant).

## 4. Configuration

Toute la configuration passe par le fichier `.env` à la racine, créé à partir de [`.env.example`](.env.example). Clés Stripe **de test** uniquement ; `.env` n'est jamais commité.

| Variable | Rôle | Exemple |
|---|---|---|
| `CLIENT_PORT` | Port du site et du back-office | `5173` |
| `VITE_SERVER_URL` | Serveur Web vers lequel Vite redirige `/api` et `/socket.io` | `http://localhost:3000` |
| `VITE_STRIPE_PUBLISHABLE_KEY` | Clé publique Stripe de test (navigateur) | `pk_test_...` |
| `SERVER_PORT` | Port du serveur Web | `3000` |
| `CLIENT_ORIGIN` | Origine autorisée à appeler le serveur | `http://localhost:5173` |
| `AI_API_URL` | API IA appelée par le serveur (8001 = mock, 8000 = vraie API) | `http://localhost:8001` |
| `AI_TIMEOUT_MS` | Délai max de l'IA avant d'afficher la boutique sans suggestions | `800` |
| `SQLITE_PATH` | Fichier de la base SQLite (relatif à la racine) | `web/server/data/flowshopper.sqlite` |
| `DATA_DIR` | Dossier des CSV pour le serveur | `data/raw` |
| `AI_EVENTS_TIMEOUT_MS` | Délai max pour transmettre un lot d'événements à l'API IA (ms) | `3000` |
| `SESSION_SECRET` | Clé de signature du cookie de session (vide = clé aléatoire à chaque démarrage) | _(vide)_ |
| `NOOK_SECRET` | Code d'accès de l'équipe Nook au back-office | `nook-bells` |
| `STRIPE_SECRET_KEY` | Clé secrète Stripe de test | `sk_test_...` |
| `STRIPE_WEBHOOK_SECRET` | Secret de signature affiché par `stripe listen` | `whsec_...` |
| `AI_PORT` | Port de la vraie API IA | `8000` |
| `AI_MOCK_PORT` | Port du mock de l'API IA | `8001` |
| `AI_DATA_DIR` | Dossier des CSV pour l'IA | `data/raw` |
| `AI_MODELS_DIR` | Dossier des modèles entraînés | `ai/models` |
| `AI_DEFAULT_K` | Nombre de produits recommandés par défaut | `5` |
| `SIMULATOR_SERVER_URL` | Serveur qui reçoit les événements simulés | `http://localhost:3000` |
| `SIMULATOR_SESSIONS` | Nombre de sessions par lancement du simulateur | `10` |
| `DOCKER_AI_API_URL` | API IA utilisée par le serveur dans Docker | `http://ai-mock:8001` |
| `E2E_BASE_URL` | Site testé par Playwright | `http://localhost:5173` |

## 5. Launch

Une commande par partie, chacune dans son terminal, depuis la racine du dépôt :

| Partie | Commande | Adresse |
|---|---|---|
| Site et back-office | `npm run dev --prefix web/client` | http://localhost:5173 |
| Serveur Web | `npm run dev --prefix web/server` | http://localhost:3000/health |
| API IA | `cd ai && .venv/bin/uvicorn flowshopper_ai.api.main:app --port 8000` | http://localhost:8000/health (docs : `/docs`) |
| Mock de l'API IA | `cd mocks/ai-api && .venv/bin/uvicorn main:app --port 8001` | http://localhost:8001/health (docs : `/docs`) |
| Simulateur de trafic | `simulator/.venv/bin/python simulator/simulate.py` | envoie vers `SIMULATOR_SERVER_URL` |
| Webhooks Stripe | `stripe listen --forward-to localhost:3000/api/payments/webhook` | route à venir côté serveur |

Par défaut, le serveur appelle le **mock** (`AI_API_URL=http://localhost:8001`). Pour brancher la vraie API, mettre `AI_API_URL=http://localhost:8000` dans `.env`.

**Tout ensemble avec Docker :**

```bash
docker compose up --build
```

Services lancés : `client` (5173), `server` (3000), `ai` (8000), `ai-mock` (8001). Le serveur utilise le mock dans Docker ; pour la vraie API, mettre `DOCKER_AI_API_URL=http://ai:8000` dans `.env`. Les modèles doivent avoir été générés dans `ai/models/` (voir Installation).

## 6. Tests

| Tests | Commande |
|---|---|
| IA (pytest) | `cd ai && .venv/bin/pytest` |
| IA avec couverture | `cd ai && .venv/bin/pytest --cov=flowshopper_ai` |
| Mock de l'API IA | `cd mocks/ai-api && .venv/bin/pytest` |
| Site (Vitest + couverture ≥ 60 %) | `npm test --prefix web/client` |
| Serveur (Vitest + couverture ≥ 60 %) | `npm test --prefix web/server` |
| Bout en bout + accessibilité (Playwright + axe, ordinateur et téléphone) | `npm test --prefix web/e2e` |

Les tests de bout en bout démarrent le site automatiquement s'il ne tourne pas déjà. Les mêmes tests tournent dans GitHub Actions ([`web-ci.yml`](.github/workflows/web-ci.yml), [`ai-ci.yml`](.github/workflows/ai-ci.yml)) à chaque pull request.

## 7. Documentation

| Document | Contenu |
|---|---|
| [CONTRACT.md](CONTRACT.md) | Contrat d'interface versionné entre les deux équipes |
| [DECISIONS.md](DECISIONS.md) | Journal des décisions et des désaccords |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Architecture, flux, modèle de données, choix techniques, performance |
| [docs/ACCESSIBILITY.md](docs/ACCESSIBILITY.md) | Accessibilité de la boutique et du back-office |
| [docs/PRIVACY.md](docs/PRIVACY.md) | Données personnelles et RGPD |
| [docs/PAYMENT.md](docs/PAYMENT.md) | Paiement Stripe en mode test et webhooks |
| [docs/INSTRUMENTATION.md](docs/INSTRUMENTATION.md) | Événements collectés et analytique |
| [docs/SIMULATOR.md](docs/SIMULATOR.md) | Simulateur de trafic |
| [docs/TESTING.md](docs/TESTING.md) | Stratégie de tests et CI |
| [docs/AI_APPROACHES.md](docs/AI_APPROACHES.md) | Comparaison des approches de recommandation avec la baseline |
| [contract/openapi.yaml](contract/openapi.yaml) | API de recommandation (OpenAPI) |
| [contract/events.schema.json](contract/events.schema.json) | Schéma des événements envoyés par le site |
| [contract/ws-messages.schema.json](contract/ws-messages.schema.json) | Schéma des messages Socket.IO |

## 8. Team

| Membre | Équipe | Parties principales |
|---|---|---|
| Personne 1 | IA | Populaires et habituels (baseline), filtre allergènes, raisons, simulateur, journal des décisions |
| Personne 2 | IA | Données et protocole d'évaluation, « N'oubliez pas… », cold start |
| Personne 3 | IA | Produits similaires, « Choisi pour vous », API FastAPI et mock |
| Personne 4 | Web | Site, serveur, connexion, Stripe, temps réel, événements, back-office, RGPD, accessibilité, CI |

### Workflow Git

- `main` est protégée : on n'y pousse jamais directement, tout passe par une pull request.
- Une branche par tâche, créée à partir de `main` à jour : `feat/ai-baseline`, `feat/web-cart`, `fix/server-webhook`, `docs/privacy`…

  ```bash
  git switch main && git pull
  git switch -c feat/ai-baseline
  ```

- Chaque pull request est relue et approuvée par un autre membre, et la CI doit être verte avant la fusion.
- Messages de commit au format [Conventional Commits](https://www.conventionalcommits.org/) : `feat(ai): add usual products baseline`, `fix(web): ...`, `docs: ...`, `test: ...`, `ci: ...`, `chore: ...`.
- Toute modification de `contract/` = nouvelle version de `CONTRACT.md` + une entrée dans `DECISIONS.md`.

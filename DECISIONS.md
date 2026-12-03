# DECISIONS.md — Journal des décisions

Une entrée par décision, **la plus récente en haut**. Chacun peut ajouter une entrée ; P1 veille au format.
Toute modification d'un fichier de `contract/` donne une entrée ici et une nouvelle version de [CONTRACT.md](CONTRACT.md).

Modèle d'entrée :

```markdown
## JJ/MM/AAAA — Titre de la décision

**Statut :** proposée | validée | remplacée par …

### Context
### Positions
### Decision
### Impact
### Contract change
```

---

## 03/12/2026 — Simulateur : rejouer l'historique réel plutôt qu'inventer des paniers

**Statut :** proposée, à valider par l'équipe

### Context

Le back-office a besoin de sessions à afficher et l'équipe IA d'un mock du site pour tester la réception des événements, avant que le site ait de vrais utilisateurs. Il fallait choisir comment fabriquer des sessions crédibles et comment les distinguer des vraies.

### Positions

- Paniers tirés au hasard dans le catalogue : simple, mais irréaliste (un vegan qui achète du jambon, des quantités absurdes).
- Rejouer les commandes passées de vrais villageois de l'historique : réaliste et cohérent avec leurs préférences déclarées.
- Désaccords : aucun pour l'instant.

### Decision

Le simulateur rejoue une commande passée d'un vrai villageois (vraies quantités), découpée en actions selon des profils (`simulator/profiles.yaml`) : suivre ou ignorer une suggestion, chercher, refaire le panier habituel. Un identifiant absent de l'historique simule un nouveau villageois qui parcourt les produits populaires. Chaque événement porte `simulated: true` et un `session_id` en `sim-…`, respecte les consentements du profil, et chaque lot (50 au plus) est validé contre `contract/events.schema.json` avant envoi à `POST /api/events`. Proposé par P1.

### Impact

- Équipe Web : la route `POST /api/events` doit stocker le champ `simulated` pour que le back-office puisse filtrer ; en attendant, `--dry-run` affiche les événements.
- Équipe IA : les événements simulés ne doivent pas servir à l'entraînement ni à l'évaluation (ils rejouent des achats déjà dans les données).
- Le taux de clic des sessions simulées ne mesure pas la qualité des modèles (les suggestions ne viennent pas de l'API IA).

### Contract change

Aucun : le simulateur suit le format v0.1 de `contract/events.schema.json`.

---

## 24/11/2026 — Organisation du dépôt et stack technique

**Statut :** proposée, à valider par l'équipe

### Context

Début du projet (J2) : il faut un dépôt commun dans lequel chacun des quatre membres peut créer sa branche et lancer le travail des autres, avant de commencer le code métier.

### Positions

- Équipe IA : Python (pandas, scikit-learn, Jupyter) comme dans le bootstrap, API FastAPI pour obtenir la documentation OpenAPI automatiquement.
- Équipe Web : React + Vite pour le site, Node.js + Express + SQLite pour le serveur (un seul fichier de base, rien à installer chez le jury), Socket.IO pour le temps réel, Stripe en mode test.
- Choix proposé pour le Web : JavaScript plutôt que TypeScript (une seule personne côté Web, 13 jours ; les schémas JSON du contrat valident déjà les données échangées) et Express plutôt que Fastify (le plus connu, exemples de webhook Stripe en Express).
- Désaccords : aucun pour l'instant.

### Decision

Un seul dépôt (monorepo) : `ai/`, `web/client`, `web/server`, `web/e2e`, `simulator/`, `mocks/ai-api/`, `contract/`, `docs/`, avec `CONTRACT.md` et `DECISIONS.md` à la racine. Configuration uniquement par `.env` (modèle : `.env.example`), lancement global par Docker Compose. Une branche par tâche et une pull request relue par un autre membre. Proposé par l'équipe, à valider en réunion.

### Impact

- Équipe IA : le code réutilisable vit dans `ai/flowshopper_ai/`, les notebooks l'importent ; le mock de l'API (port 8001) permet au Web d'avancer sans attendre.
- Équipe Web : le squelette client / serveur / tests e2e est prêt, la CI tourne dès la première pull request.
- Planning : conforme au plan J1–J2 (dépôt, squelette FastAPI, mock, CONTRACT.md v0.1).

### Contract change

CONTRACT.md v0.1 (première version).

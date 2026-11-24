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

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

## 04/12/2026 — Règle commune pour les champs allergènes vides, selon la catégorie

**Statut :** validée par l'équipe

### Context

Au 03/12, trois règles différentes coexistaient dans le code pour un produit au champ `allergens` vide (603 produits sur 896), voir l'entrée du 01/12. Un même villageois allergique recevait donc des listes différentes selon la fonction. Le catalogue ne distingue pas « aucun allergène » de « non renseigné » ; or tous les produits Household (105), Personal Care (95) et Pet (30) ont un champ vide, ainsi que 286 produits Food sur 571, 59 Beverages sur 65 et 28 Baby sur 30.

### Positions

- P1 (`safety.py`) : règle stricte, un champ vide est inconnu, donc exclu pour tout villageois allergique, quelle que soit la catégorie. Conforme au sujet, mais aucun produit d'entretien, d'hygiène ou pour animaux n'était proposé aux allergiques.
- P2 (cold start) : un champ vide vaut « aucun allergène », donc autorisé partout. Trop permissif pour les aliments : 116 villageois allergiques sur 137 recevaient un aliment au champ inconnu dans leur top 5.
- P3 (produits similaires) : règle par étages, un champ vide est sûr pour un produit non comestible ou un fruit ou légume, sinon seulement si un label « sans… » couvre l'allergène.
- Point d'accord : un champ allergènes n'a de sens que pour ce qui se mange, se boit ou se donne à un bébé.

### Decision

Une seule règle, appliquée par `safety.py` :

- **Food, Beverages, Baby** : champ vide = inconnu = **exclu** pour un villageois qui a déclaré une allergie (règle du sujet).
- **Household, Personal Care, Pet** : champ vide = ne s'applique pas = **autorisé**.
- Dans toutes les catégories, un allergène déclaré présent dans le produit l'exclut toujours. Une catégorie inconnue est traitée comme comestible (stricte).
- Inchangé : régimes vérifiés sur les labels Food et Beverages (vegan vaut végétarien), produit absent du catalogue retiré, aucun effet pour un villageois sans allergie déclarée.

Chaque fonction de recommandation appelle `filter_safe()` **en dernier** (ou `safe_mask()` avant de classer) au lieu de sa propre règle. Validé par l'équipe le 04/12, code et tests par P1.

### Impact

- Produits proposables aux 137 villageois allergiques (allergènes et régimes déclarés) : **avant 96 à 289, 216 en moyenne sur 896 ; après 326 à 519, 446 en moyenne**. Chacun retrouve exactement les 230 produits Household, Personal Care et Pet ; aucun aliment au champ vide n'est ajouté.
- Baseline avec filtre (k = 5) : habituels fréquence + récence, precision@5 0,7697 → 0,7707, ndcg@5 0,7808 → 0,7815, couverture 58,7 % → 60,9 % ; populaires inchangés.
- P2 : le cold start doit appeler `filter_safe()` en dernier (il laisse aujourd'hui passer les aliments au champ vide).
- P3 : `similar.py` et `for_you.py` doivent appeler `filter_safe()` au lieu de `_safe_mask` ; l'API doit découper les allergènes déclarés sur `|` (ou passer la chaîne brute à `safety.py`, qui la découpe).
- Tests : `ai/tests/test_safety.py` vérifie chaque catégorie et la règle sur les 137 villageois allergiques du jeu fourni.

### Contract change

Aucun changement de format. Règle écrite dans la section 6 de CONTRACT.md, version 0.2 (06/12/2026).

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

## 03/12/2026 — Définitions de « populaire » et « habituel » (baseline)

**Statut :** proposée, à valider par l'équipe

### Context

Le sujet pose deux questions : un produit est-il populaire parce qu'il a été acheté souvent, ou parce que beaucoup de villageois différents l'ont acheté ? Un produit acheté dix fois l'an dernier est-il plus « habituel » qu'un produit acheté trois fois le mois dernier ? La réponse devait être mesurée maintenant, car cette baseline est le score que « N'oubliez pas… » (P2) et « Choisi pour vous » (P3) doivent battre, et l'API (P3) doit savoir quelle variante servir.

### Positions

- Populaire : « nombre de commandes contenant le produit » (suit la fréquence de rachat) contre « nombre de villageois distincts » (résiste à un seul gros acheteur et donne une raison plus parlante).
- Habituel : « fréquence seule » (simple, stable) contre « fréquence + récence » (suit les changements d'habitude, mais ajoute un paramètre, la demi-vie).
- Dans la section 3 de AI_APPROACHES.md, P2 comparait ses modèles à des baselines provisoires (`share_all`, `share_last5`) en attendant celle-ci.

### Decision

- **Populaire = nombre de commandes contenant le produit.** Une ligne compte une fois, quelle que soit la quantité. Résultat : ndcg@5 0,171 contre 0,155. La variante « villageois distincts » reste disponible pour l'affichage.
- **Habituel = fréquence pondérée par la récence**, avec une demi-vie de 30 jours choisie sur une validation (dernière commande du train cachée), jamais sur le test. Résultat : precision@5 0,786 contre 0,758 pour la fréquence seule.
- La raison affichée reste un fait vérifiable : « Dans 8 de vos 10 dernières commandes », ou « Vous l'avez déjà acheté 4 fois » si le produit n'est plus dans les 10 dernières.

Proposé par P1, à partir des mesures de `notebooks/02_baseline.ipynb`.

### Impact

- Équipe IA : la baseline officielle est « habituels / récence » (precision@5 0,7858, ndcg@5 0,7940 sans filtre). P2 peut remplacer ses baselines provisoires par celle-ci : son gradient boosting (0,7915) la bat de 0,6 point. P2 peut aussi remplacer sa popularité provisoire du cold start par `fit_popular`. P3 sert `recommend_popular_with_reasons` et `recommend_usual_with_reasons` dans l'API.
- Équipe Web : « Populaires » est la suggestion non personnalisée, montrée aussi à un villageois qui refuse la personnalisation. Il reste à choisir la raison affichée (« Populaire sur l'île » ou « Acheté par N villageois »).
- Planning : aucun retard.

### Contract change

Aucune. Les routes `popular` et `usual` de la section 5 de CONTRACT.md ne changent pas.

---

## 01/12/2026 — Champ allergènes vide traité comme inconnu, donc non sûr

**Statut :** remplacée par l'entrée du 04/12/2026 (règle commune par catégorie)

### Context

Le filtre de sécurité commun (`ai/flowshopper_ai/safety.py`) est appelé en dernier par toutes les fonctions de recommandation. Il fallait décider quoi faire d'un produit dont le champ `allergens` est vide : 603 produits sur 896 sont dans ce cas, dont tous les produits Household, Personal Care et Pet. Le catalogue ne distingue pas « aucun allergène » de « allergènes non renseignés ». La décision devait être prise maintenant, car P2 (cold start) et P3 (similaires, « Choisi pour vous ») branchent le filtre dès cette semaine.

### Positions

- Règle du sujet : « An unknown allergen field is never treated as safe ».
- Option stricte (P1) : un champ vide est inconnu, donc exclu pour tout villageois qui a déclaré au moins une allergie. Pour un villageois sans allergie déclarée, le champ vide ne pose pas de problème.
- Option souple : considérer un champ vide comme « aucun allergène ». Elle a été écartée, car elle contredit le sujet et peut exposer un villageois allergique.
- Point relevé : le cold start actuel (branche de P2) garde les produits à champ vide. Il devra appeler `filter_safe` en dernier.

### Decision

Option stricte. Un produit est exclu s'il contient un allergène déclaré, ou si son champ allergènes est vide alors que le villageois a déclaré une allergie. Les régimes déclarés (`vegan`, `vegetarian`, `gluten_free`) sont vérifiés sur les labels des produits Food et Beverages ; un produit vegan convient aussi au régime végétarien. Un produit absent du catalogue est retiré. Proposé par P1, à valider par l'équipe.
- Position de P2 (cold start, branche `docs/ai-approaches-p2`) : un champ vide vaut « aucun allergène ». P2 l'a vérifié en cherchant dans les noms de produits des aliments qui contiennent normalement un allergène (aucun cas trouvé), et note lui-même que la règle doit être confirmée et alignée sur `safety.py`.
- Position de P3 (produits similaires, branche `feature/ai-api`) : une règle par étages. Un champ vide est sûr pour un produit non comestible (sans valeur énergétique) ou pour un fruit ou légume. Pour un autre aliment, il n'est sûr que si un label « sans… » couvre l'allergène (`gluten_free` pour gluten, `lactose_free` pour milk).
- Désaccord : les trois règles donnent des listes différentes pour un même villageois allergique. Il faut une seule règle, appliquée par une seule fonction.

### Decision

Option stricte. Un produit est exclu s'il contient un allergène déclaré, ou si son champ allergènes est vide alors que le villageois a déclaré une allergie. Les régimes déclarés (`vegan`, `vegetarian`, `gluten_free`) sont vérifiés sur les labels des produits Food et Beverages ; un produit vegan convient aussi au régime végétarien. Un produit absent du catalogue est retiré. Proposé par P1, à valider par l'équipe. La règle par étages de P3 est la piste d'assouplissement la plus défendable : si l'équipe la retient, elle sera ajoutée dans `safety.py`, avec ses tests, pour que toutes les fonctions l'appliquent de la même façon.

### Impact

- Les 137 villageois allergiques ne se voient proposer que 96 à 289 produits (216 en moyenne sur 896). Les listes restent remplissables, mais aucun produit d'entretien, d'hygiène ou pour animaux ne leur est recommandé.
- Équipe IA : chaque fonction appelle `filter_safe` (ou `safe_mask` avant le classement), sans réécrire son propre filtre. Les tests `ai/tests/test_safety.py` vérifient la règle sur tous les villageois allergiques du jeu fourni.
- Équipe Web : un produit exclu pour cause d'allergène peut déclencher « Remplacer par… ». La fiche produit peut afficher « allergènes non renseignés ».
- Planning : aucun retard. Le filtre est livré avant le cold start et l'hybride.

### Contract change

Aucune pour l'instant. La règle sera écrite dans la section 6 de CONTRACT.md à la prochaine version du contrat.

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

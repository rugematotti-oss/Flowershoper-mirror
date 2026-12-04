# AI_APPROACHES.md — Comparaison des approches de recommandation

Toutes les approches sont évaluées avec le protocole défini dans `ai/flowshopper_ai/evaluation.py`, sur des données mises de côté, avec des métriques de classement à k petit. Lorsque le protocole diffère selon la fonctionnalité, les conditions particulières sont précisées dans la section correspondante.

## 1. Protocole d'évaluation

### Données

Trois fichiers CSV fournis dans `data/raw/` : 896 produits, 1000 villageois et l'historique des commandes (une ligne par produit commandé, avec `order_id`, `user_id`, `order_number`, `order_date`, `product_id`, `quantity`). Aucune donnée externe n'est utilisée.

### Découpage temporel (`data.temporal_split`)

Pour chaque villageois, **sa dernière commande constitue le jeu de test** et toutes les commandes précédentes constituent le jeu d'entraînement. L'ordre est déterminé par `order_number` (vérifié : pour tous les villageois, les dates de commande croissent avec `order_number`).

| | Valeur |
|---|---|
| Villageois évalués | 989 sur 1000 (aucun villageois sans commande ; les 11 autres n'ont qu'une seule commande, donc pas de données d'entraînement) |
| Lignes d'entraînement | 402 036 |
| Lignes de test | 19 092 (environ 19 produits par commande test) |

Pourquoi un découpage temporel : un découpage aléatoire pourrait laisser le modèle apprendre à partir d'une commande récente d'un villageois, puis être évalué sur une commande plus ancienne du même villageois. Le modèle aurait alors accès à des informations futures et les scores seraient artificiellement élevés. Ici, l'historique propre à chaque villageois utilisé par un recommandeur est antérieur à la commande à prédire (voir les limites concernant les données des autres villageois).

Un test automatisé (`tests/test_data.py`) vérifie qu'aucune commande n'est présente à la fois dans l'entraînement et dans le test, et que, pour chaque villageois, les commandes d'entraînement précèdent la commande de test.

Règle d'utilisation : un recommandeur est construit **uniquement à partir des données d'entraînement**. Les données de test servent uniquement à mesurer ses performances.

### Métriques (`evaluation.py`)

Un recommandeur propose une liste de k produits. Cette liste est comparée aux produits de la commande de test.

| Métrique | Question posée | Précision sur son utilisation |
|---|---|---|
| Precision@k | Parmi les produits proposés, quelle proportion est pertinente ? | Divisée par `k`, et non par la longueur réelle de la liste : proposer moins de k produits est pénalisé |
| Recall@k | Parmi les produits achetés par le villageois, quelle proportion a été retrouvée ? | Dépend du nombre de produits pertinents dans la commande |
| NDCG@k | Les produits pertinents sont-ils placés en haut de la liste ? | Normalisée entre 0 et 1 |
| Couverture | Quelle part du catalogue apparaît au moins une fois dans les recommandations ? | Utilisée notamment pour « Recommended for you » |

La fonction `evaluate(recommend, train, test, k, catalog_size)` applique le même principe d'évaluation à un recommandeur dont la fonction `recommend(user_id, k)` renvoie une liste d'identifiants de produits. Les métriques sont ensuite moyennées sur les villageois évalués.

### Valeur de k

**k = 5** : le sujet demande des listes courtes (« une poignée de produits »). Comme une commande contient environ 19 produits, le Recall@5 est plafonné autour de 0,26, même pour une liste parfaite. Les valeurs de rappel sont donc relativement faibles par construction ; les comparaisons entre approches sont plus importantes que leur valeur absolue.

### Score de référence

Un recommandeur volontairement naïf, qui propose les cinq produits les plus achetés de toute l'île à tous les villageois, donne :

| Precision@5 | Recall@5 | NDCG@5 | Couverture |
|---|---|---|---|
| 0,165 | 0,044 | 0,171 | 0,0056 (5 produits sur 896) |

> Note : le protocole d'évaluation annoncé comme fourni par l'équipe pédagogique ne figurait pas dans l'archive à la date de rédaction. Le protocole ci-dessus est celui défini par l'équipe IA ; il devra être comparé au protocole officiel si celui-ci est transmis.

### Limites

- Le découpage est temporel **par villageois**, et non à une date unique : les commandes de test s'étalent du 29/11/2025 au 31/10/2026, tandis que les données d'entraînement vont jusqu'au 28/10/2026. Pour un villageois dont la dernière commande est ancienne, les modèles peuvent donc apprendre à partir de commandes plus récentes d'autres villageois. Son propre historique n'est pas touché, mais des tendances globales, comme la saisonnalité, peuvent l'être. Tous les recommandeurs partagent le même entraînement et le même test : ils sont donc comparés dans les mêmes conditions. En revanche, les valeurs absolues peuvent être légèrement optimistes. Cet effet n'a pas été mesuré.
- Une seule commande de test est utilisée par villageois : les scores comportent une marge d'incertitude, mesurée avec plusieurs tirages uniquement pour le cold start.
- Les métriques mesurent l'accord avec les achats passés, et non la satisfaction réelle des villageois.

## 2. Références : produits tendance et produits habituels

À compléter. Éléments attendus : les variantes comparées (achats vs nombre de villageois différents, fréquence seule vs fréquence combinée à la récence) et leurs scores (P1).

## 3. Racheter un produit (« Buy it again »)

### Problème

Pour un villageois et un produit **déjà acheté**, prédire si ce produit sera présent dans sa **prochaine commande** (classification binaire). Le modèle classe ensuite les produits selon leur probabilité de réachat et propose les meilleurs résultats, ou aucune suggestion si aucun produit n'atteint le niveau de confiance requis.

Ce que montrent les données, calculé sur l'entraînement et le test :

| Mesure | Valeur | Conséquence |
|---|---|---|
| Part des produits de la commande test déjà achetés auparavant | 88,2 % | La plupart des achats sont des rachats : le problème est pertinent |
| Nombre moyen de produits candidats par villageois (produits déjà achetés) | 65,8 | Le modèle choisit cinq produits parmi environ 66 |
| Part des candidats retrouvés dans la commande suivante | 28,7 % | Les classes sont déséquilibrées : l'accuracy est peu pertinente (répondre « non » partout donnerait environ 71 %) |

### Construction du jeu d'entraînement (`build_features`)

Pour chaque commande `t` d'un villageois, à partir de la deuxième commande, les candidats sont les produits achetés **avant** `t`. Le label vaut 1 si le produit apparaît dans la commande `t`. Cette construction donne 1 173 172 lignes sur le jeu d'entraînement.

**Absence de fuite de données** : les variables associées à une commande cible utilisent uniquement les commandes strictement antérieures. Un test automatisé (`tests/test_buy_again.py`) le vérifie : modifier une commande future ne change aucune variable calculée pour les commandes précédentes.

Les huit variables utilisées sont :

| Variable | Signification |
|---|---|
| `n_purchases` | Nombre de commandes précédentes contenant le produit |
| `share_all` | Part des commandes précédentes contenant le produit |
| `share_last5` | Même mesure sur les cinq dernières commandes |
| `orders_since_last` | Nombre de commandes depuis le dernier achat (0 = commande précédente) |
| `mean_gap` | Écart moyen, en commandes, entre deux achats : mesure de régularité |
| `due_ratio` | `orders_since_last / mean_gap` : au-dessus de 1, le produit est considéré comme « en retard » |
| `n_history_orders` | Taille de l'historique du villageois |
| `avg_basket` | Taille moyenne des commandes précédentes du villageois |

Aucune variable ne décrit la santé du villageois : seules ses commandes passées sont utilisées.

### Approches comparées

| Approche | Détail |
|---|---|
| Baseline « fréquence » | Classe les produits déjà achetés selon `share_all` |
| Baseline « récente » | Classe les produits selon `share_last5` |
| Régression logistique | Variables standardisées |
| Forêt aléatoire | 100 arbres, profondeur 12, 50 échantillons minimum par feuille, 30 % des lignes par arbre |
| Gradient boosting | `HistGradientBoostingClassifier`, 200 itérations, taux d'apprentissage 0,1, profondeur 6 |

Les baselines de cette comparaison sont **provisoires** : ce sont des classements fondés sur une seule variable, en attendant la baseline « usuels » du module `popular` / `usual` (fréquence + récence).

Pour gérer le déséquilibre des classes, l'accuracy n'est pas utilisée. Les approches sont comparées avec les mêmes métriques de classement que le reste du projet. Aucun `class_weight` n'est appliqué, afin de conserver des probabilités interprétables et de donner un sens au seuil de confiance.

### Résultats (k = 5, même protocole, 989 villageois)

| Approche | Precision@5 | Recall@5 | NDCG@5 | Couverture | Entraînement |
|---|---|---|---|---|---|
| Baseline fréquence | 0,7519 | 0,2168 | 0,7638 | 0,5993 | |
| Baseline récente | 0,7715 | 0,2229 | 0,7779 | 0,5971 | |
| Régression logistique | 0,7808 | 0,2255 | 0,7889 | 0,5859 | 1,5 s |
| Forêt aléatoire | **0,7956** | **0,2352** | **0,8027** | 0,6083 | 13,0 s |
| Gradient boosting | 0,7915 | 0,2339 | 0,7981 | 0,6105 | 3,8 s |

Les trois modèles dépassent les deux baselines. Le gain reste modeste : environ 2,4 points de Precision@5 pour la forêt et 2,0 points pour le gradient boosting par rapport à la meilleure baseline. Cette baseline est déjà forte parce que 88 % des achats sont des rachats : un simple classement par habitude capture une grande partie du comportement.

La couverture a peu de signification pour cette fonctionnalité, puisque seuls des produits déjà achetés peuvent être recommandés. Elle est donnée à titre indicatif.

### Seuil de confiance

Le sujet demande de ne pas proposer un produit lorsque la confiance du modèle est insuffisante. Le seuil est choisi sur une **validation interne** (la dernière commande du jeu d'entraînement est masquée), puis confirmé sur le test. Le jeu de test n'est donc jamais utilisé pour choisir le seuil.

| Seuil | Produits proposés / villageois (validation) | Villageois avec au moins une suggestion (validation) | Précision des produits proposés (validation) | Précision (test) |
|---|---|---|---|---|
| 0,0 à 0,4 | 4,99 | 100 % | 0,795 | 0,789 |
| 0,5 | 4,88 | 98,4 % | 0,804 | 0,802 |
| 0,6 | 4,82 | 98,3 % | 0,806 | 0,805 |
| **0,7** | **4,54** | **95,9 %** | **0,810** | **0,813** |
| 0,8 | 2,95 | 80,7 % | 0,830 | 0,830 |

La précision augmente avec le seuil et les résultats de validation et de test diffèrent de moins d'un point. La probabilité du modèle exprime donc une confiance relativement cohérente. Au-dessus de 0,7, la perte de couverture devient toutefois importante : environ 19 % des villageois n'ont plus aucune suggestion, pour seulement deux points de précision supplémentaires.

**Seuil retenu : 0,7** (`DEFAULT_THRESHOLD`). Son effet sur la précision moyenne est limité, car les cinq premiers résultats sont déjà solides. Il sert surtout de garde-fou pour les cas où le modèle est incertain.

### Choix : gradient boosting

| Critère | Forêt aléatoire | Gradient boosting |
|---|---|---|
| Precision@5 / NDCG@5 | 0,7956 / 0,8027 | 0,7915 / 0,7981 |
| Entraînement | 13,0 s | 3,8 s (environ 3,4 fois plus rapide) |

L'écart de qualité (0,004) est faible. Il n'a pas été mesuré sur plusieurs tirages : nous ne concluons donc pas que la forêt est significativement meilleure. Le **gradient boosting** est retenu pour son temps d'entraînement plus court. Le modèle sauvegardé (`ai/models/buy_again.joblib`) pèse 718 Ko.

### Limites

- Les baselines sont provisoires et devront être comparées à celle du module `popular` / `usual`.
- Un seul découpage entraînement / test est utilisé pour comparer les modèles ; aucun test sur plusieurs tirages n'a été réalisé.
- Les hyperparamètres ne sont pas optimisés : des valeurs raisonnables par défaut ont été utilisées.
- Cette fonctionnalité ne gère pas directement la sécurité liée aux allergènes. Le filtre commun (`safety.py`) doit être appliqué après le modèle, dans l'API.

## 4. Produits similaires (« Similar products »)

### Objectif

Pour un produit donné, proposer des produits similaires issus du catalogue. Le recommandeur doit identifier des alternatives pertinentes tout en évitant de proposer le produit lui-même, des doublons ou des produits correspondant à une autre taille du même produit.

Les recommandations sont limitées à la même grande catégorie de produits. Le système peut également appliquer des filtres concernant les allergènes, les régimes alimentaires, la disponibilité en stock et la sous-catégorie.

### Approches comparées

Trois modes de similarité sont disponibles dans `ai/flowshopper_ai/recommenders/similar.py` :

| Approche | Principe | Signaux utilisés |
|---|---|---|
| TF-IDF | Compare les descriptions textuelles des produits à l'aide de vecteurs TF-IDF et de la similarité cosinus | Nom, marque et informations textuelles disponibles |
| Numérique | Compare les caractéristiques numériques des produits | Prix unitaire et informations nutritionnelles disponibles |
| Blend | Combine les similarités textuelles, numériques et la proximité de sous-catégorie | Texte, données numériques et sous-catégorie |

Dans le mode combiné, les poids utilisés sont :

- Texte : `0.55`
- Similarité numérique : `0.30`
- Sous-catégorie : `0.15`

Le score textuel est normalisé avant la combinaison pondérée. Pour les données numériques, les prix ne sont comparés que lorsque les produits utilisent la même base d'unité (par exemple, kilogramme, litre ou pièce). Les valeurs manquantes ne sont pas assimilées à des valeurs nulles.

### Règles de filtrage

Le recommandeur applique plusieurs règles pour éviter les recommandations incohérentes :

- Le produit source n'est jamais recommandé.
- Les produits d'une autre grande catégorie sont exclus.
- Les variantes de taille et les doublons détectés à partir du nom normalisé sont supprimés.
- Les produits indisponibles sont exclus par défaut.
- Les filtres d'allergènes et de régimes alimentaires peuvent être appliqués.
- Un seuil minimal de similarité est utilisé (`min_score=0.2` par défaut).

Ces règles peuvent réduire le nombre de résultats, même lorsqu'un score de similarité existe.

### Vérification qualitative

Trois produits de référence ont été utilisés pour examiner les résultats des différentes approches.

| Produit de référence | TF-IDF | Numérique | Blend |
|---|---|---|---|
| Baguette gastronomique, 1 pièce (`FS-0001`) | Aucun résultat retenu | Résultats parfois éloignés, notamment de la farine | Pain tranché, pain multigrains, pain complet et brioche |
| Boisson au riz, 1 L (`FS-0100`) | Aucun résultat retenu | Boisson à l'avoine, mais aussi des produits moins pertinents | Boissons à l'avoine, aux amandes, au soja et lait |
| Assouplissant textile, 2 L (`FS-0700`) | Aucun résultat retenu | Produits d'entretien parfois éloignés | Eau de Javel, nettoyant pour sols et autres produits de lessive |

### Analyse des résultats

**TF-IDF :** le modèle calcule bien des similarités textuelles. Cependant, les meilleurs candidats pour les trois produits de référence étaient souvent des produits très proches du produit source, notamment des variantes commercialisées sous une autre marque. La suppression des doublons et des variantes similaires élimine ces candidats. Les résultats suivants peuvent alors être inférieurs au seuil minimal de 0,2. L'absence de recommandation ne signifie donc pas que le calcul TF-IDF ne fonctionne pas : elle résulte des règles de filtrage et du seuil de sélection.

**Similarité numérique :** cette approche trouve des produits ayant des caractéristiques numériques proches, mais ces caractéristiques ne suffisent pas toujours à garantir une similarité fonctionnelle. Par exemple, deux produits peuvent avoir des prix ou des valeurs nutritionnelles proches sans être des alternatives pertinentes.

**Approche combinée :** le mode `blend` donne les résultats qualitativement les plus cohérents sur les trois exemples étudiés. La combinaison des informations textuelles, numériques et de la sous-catégorie permet de mieux équilibrer la proximité des caractéristiques et la pertinence du produit proposé.

### Choix : approche combinée

Le mode **`blend`** est retenu comme approche par défaut. Il fournit le meilleur compromis qualitatif parmi les trois modes testés.

La similarité numérique seule peut produire des correspondances trop larges. TF-IDF seul peut ne retourner aucun résultat après les règles de suppression des doublons et le seuil minimal. La combinaison permet de limiter ces faiblesses.

### Limites

- La vérification présentée est qualitative et porte sur trois produits de référence. Elle ne constitue pas une évaluation statistique représentative de l'ensemble du catalogue.
- Aucun jeu de vérité terrain annoté manuellement n'a été utilisé pour mesurer la pertinence réelle des produits similaires.
- Les produits dont les données textuelles ou numériques sont incomplètes peuvent obtenir des scores moins fiables.
- Le seuil minimal et les poids de combinaison sont des paramètres de conception ; ils n'ont pas fait l'objet d'une optimisation statistique exhaustive.

## 5. Recommandations personnalisées (« Recommended for you »)

### Objectif

Proposer à chaque villageois des produits qu'il n'a pas encore achetés, en utilisant son historique de commandes et les relations entre produits.

L'approche combine deux familles de signaux :

- **Filtrage collaboratif :** exploite les habitudes d'achat communes entre villageois ou les relations entre produits.
- **Filtrage basé sur le contenu :** utilise les caractéristiques des produits déjà achetés par le villageois pour trouver des produits similaires.

L'implémentation se trouve dans `ai/flowshopper_ai/recommenders/for_you.py`.

### Approches comparées

Deux modèles collaboratifs sont comparés :

| Approche | Principe |
|---|---|
| Item-kNN | Identifie les produits associés aux produits déjà achetés, à partir des similarités entre produits dans la matrice villageois-produits |
| SVD | Utilise une décomposition en valeurs singulières pour apprendre des facteurs latents représentant les relations entre villageois et produits |

Ces modèles sont comparés seuls et combinés avec le modèle de contenu.

La combinaison hybride utilise un paramètre `alpha` :

- `alpha = 0` : contenu uniquement.
- `alpha = 1` : filtrage collaboratif uniquement.
- `alpha = 0.5` : combinaison équilibrée des deux signaux.

Les scores des deux sources sont normalisés avant leur combinaison. Le système exclut les produits déjà achetés par le villageois. Si l'une des sources de scores ne fournit pas de signal exploitable, le modèle peut s'appuyer sur l'autre source.

### Protocole d'évaluation

Le protocole repose sur un découpage temporel des commandes :

- Les modèles collaboratifs sont entraînés uniquement sur les commandes d'entraînement.
- Les produits de la commande de test déjà achetés auparavant sont exclus des cibles à prédire.
- Les produits de test sont filtrés selon leur présence dans le catalogue, leur disponibilité en stock et les règles de sécurité.
- Le modèle de contenu est entraîné sur le catalogue.
- Les recommandations sont également filtrées selon les règles de sécurité et la disponibilité en stock.
- Les métriques sont calculées à `k = 5`.

L'évaluation porte sur 726 villageois pour lesquels les conditions de test et les données nécessaires sont réunies. La couverture est calculée sur le catalogue de produits disponibles en stock.

### Résultats

| Approche | Precision@5 | Recall@5 | NDCG@5 | Couverture |
|---|---|---|---|---|
| Contenu uniquement | 0,0047 | 0,0087 | 0,0058 | 0,3326 |
| Item-kNN hybride (`alpha=0.5`) | 0,0242 | 0,0489 | 0,0414 | 0,2775 |
| Item-kNN uniquement (`alpha=1`) | **0,0355** | **0,0739** | **0,0617** | 0,1956 |
| SVD hybride (`alpha=0.5`) | 0,0165 | 0,0381 | 0,0297 | **0,4052** |
| SVD uniquement (`alpha=1`) | 0,0215 | 0,0445 | 0,0395 | 0,3091 |

Les résultats montrent un compromis entre pertinence et couverture :

- **Item-kNN uniquement** obtient les meilleures valeurs de Precision@5, Recall@5 et NDCG@5. Il fournit les recommandations les plus pertinentes selon les métriques utilisées.
- **SVD hybride** obtient la meilleure couverture du catalogue, avec 0,4052. Il fait apparaître une plus grande diversité de produits dans les recommandations.
- Les deux approches hybrides combinent les signaux collaboratifs et les caractéristiques du contenu, mais ne dépassent pas systématiquement leurs versions collaboratives seules sur les métriques de pertinence.
- Le contenu seul obtient les scores de pertinence les plus faibles dans cette expérience.

### Temps de calcul mesurés

Les mesures suivantes proviennent de l'expérience de comparaison des modèles :

| Approche | Temps d'entraînement du modèle collaboratif | Temps moyen d'évaluation par villageois |
|---|---:|---:|
| Item-kNN | 0,198 s | 5,764 ms (contenu seul) ; 6,290 ms (hybride) ; 1,971 ms (collaboratif seul) |
| SVD | 0,265 s | 6,499 ms (hybride) ; 2,734 ms (collaboratif seul) |

Le modèle de contenu a été entraîné en environ 1,365 s. Ces temps correspondent au script de comparaison et à son protocole d'évaluation ; ils ne représentent pas la latence mesurée d'une requête HTTP sur l'API complète.

### Choix et compromis

Les résultats ne désignent pas une approche unique comme meilleure sur tous les critères :

- Pour maximiser la pertinence des recommandations, **Item-kNN seul** est le meilleur choix selon les métriques de classement mesurées.
- Pour augmenter la diversité des produits proposés, **SVD hybride** est le meilleur choix selon la couverture du catalogue.
- Les approches hybrides restent intéressantes lorsque l'objectif est de combiner les habitudes d'achat avec les caractéristiques des produits.

Le choix final dépend donc de la priorité fonctionnelle : pertinence immédiate ou diversité du catalogue.

### Limites

- L'évaluation porte sur 726 villageois après application des filtres et conditions de disponibilité ; ses résultats ne sont pas directement comparables à ceux de la baseline globale de la section 1.
- Le contenu seul utilise les produits déjà achetés comme points de départ pour rechercher des produits similaires. Il ne s'agit pas d'un classement global indépendant de l'historique du villageois.
- La comparaison ne prouve pas qu'une différence de score est statistiquement significative : aucun intervalle de confiance ni test statistique n'a été calculé pour ces variantes.
- Les mesures de temps proviennent du script de comparaison et ne remplacent pas un benchmark de l'API en conditions réelles.
- L'intégration complète de cette fonctionnalité dans le pipeline de cold start doit être vérifiée séparément.
- Dans l'API, la génération des explications dépend encore de l'implémentation de `for_you_reason` fournie par P1. La fonctionnalité ne doit pas être considérée comme entièrement opérationnelle tant que cette dépendance n'est pas résolue.

## 6. Démarrage à froid (« Cold start »)

### Principe

Un nouveau villageois ne possède pas encore d'historique de commandes : la fonctionnalité « N'oubliez pas… » n'a donc rien à prédire. Le système adapte sa stratégie au nombre de commandes disponibles et n'utilise **que les informations déclarées par le villageois** (régimes alimentaires, allergènes, catégories favorites), jamais des informations supposées à son sujet.

| Nombre de commandes | Stratégie (`choose_strategy`) |
|---|---|
| 0 | `declared_preferences` : produits populaires filtrés selon les préférences déclarées |
| 1 | `preferences_and_history` : produits les plus fréquents de sa commande, complétés par les préférences |
| 2 ou plus | `history` : recommandations « N'oubliez pas… », complétées par les habitudes puis les préférences |

### Préférences déclarées (`recommend_cold_start`)

Dans les données, 596 villageois sur 1000 ont des catégories favorites, 104 ont déclaré un régime alimentaire et 137 ont déclaré un allergène. Pour les autres, le démarrage à froid repose uniquement sur la popularité.

Les règles sont appliquées dans cet ordre :

1. **Allergène déclaré :** le produit concerné n'est jamais recommandé, quel que soit son score ou la catégorie favorite.
2. **Régimes déclarés :** le produit doit porter tous les labels demandés. Un produit `vegan` est également considéré comme `vegetarian`. Les régimes ne s'appliquent qu'aux catégories alimentaires (`Food` et `Beverages`).
3. **Classement :** les produits des catégories favorites sont prioritaires, puis les produits sont classés selon leur popularité, mesurée par le nombre de villageois différents les ayant achetés.

Un test vérifie que toute information qui n'a pas été déclarée dans le dictionnaire de préférences est ignorée.

### Protocole d'évaluation du cold start

Les nouveaux villageois sont simulés avec `hide_history` : pour un échantillon de villageois, seules leurs `n` premières commandes sont conservées. Deux cents villageois sont tirés au hasard parmi les villageois évalués, avec cinq tirages différents (graines 42 à 46).

La popularité et le modèle « N'oubliez pas… » sont construits **sans les données de ces villageois**. La cible reste toujours la même (la dernière commande) ; seule la quantité d'historique disponible change. Les différents points de la courbe sont donc comparables.

### Résultats : Precision@5, moyenne de cinq tirages

| Nombre de commandes | Popularité globale | Préférences déclarées | Habitudes + préférences | N'oubliez pas (sans seuil) | Pipeline seuil 0,3 | Pipeline seuil 0,5 | Pipeline seuil 0,7 |
|---|---|---|---|---|---|---|---|
| 0 | 0,143 | 0,163 | 0,163 | 0,163 | 0,163 | 0,163 | 0,163 |
| 1 | 0,143 | 0,163 | **0,420** | 0,375 | 0,375 | 0,417 | 0,420 |
| 2 | 0,143 | 0,163 | 0,463 | **0,504** | 0,504 | 0,468 | 0,462 |
| 3 | 0,143 | 0,163 | 0,530 | 0,536 | 0,536 | 0,544 | 0,531 |
| 5 | 0,143 | 0,163 | 0,569 | 0,574 | 0,574 | 0,576 | 0,579 |
| 10 | 0,143 | 0,163 | 0,623 | 0,614 | 0,614 | 0,614 | 0,615 |

Les approches « pipeline » prennent les produits dont le score dépasse le seuil de confiance du modèle, puis complètent la liste avec les habitudes et enfin les préférences.

L'écart-type de Precision@5 entre les tirages est d'environ 0,009 à 0,022 selon les cas. Une différence doit donc dépasser nettement cet ordre de grandeur pour être considérée comme convaincante.

### Interprétation

- **n = 0 :** les préférences déclarées font légèrement mieux que la popularité seule (0,163 contre 0,143). L'écart est du même ordre que l'écart-type : le gain reste à confirmer avec davantage de tirages.
- **n = 1 :** les habitudes devancent le classifieur (0,420 contre 0,375), avec un écart supérieur à l'écart-type. Avec une seule commande, le classifieur ne dispose pas encore de suffisamment de régularité à exploiter.
- **n = 2 :** le classifieur passe devant (0,504 contre 0,463). L'écart est proche de deux fois l'écart-type du classifieur (0,022) : cette conclusion reste fragile et doit être confirmée avec davantage de tirages.
- **n ≥ 3 :** les approches sont à moins d'un point l'une de l'autre, ce qui est du même ordre que le bruit mesuré. Aucune conclusion nette ne peut être tirée entre elles.
- **Seuil de confiance :** à n = 2, les seuils 0,5 et 0,7 donnent des résultats légèrement inférieurs à la variante sans seuil (0,468 et 0,462 contre 0,504). Le modèle, entraîné principalement sur des historiques plus longs, semble sous-estimer sa confiance avec peu de commandes et se tait alors que les habitudes donnent de meilleurs résultats. Cette mesure complète toujours la liste : elle ne récompense donc pas directement le fait de ne rien proposer. L'intérêt du seuil se situe surtout dans l'interface, où « N'oubliez pas… » ne doit s'afficher que lorsque le modèle est suffisamment sûr.

### Choix

Les seuils de bascule retenus sont :

- **1 commande :** utilisation des habitudes (`MIN_ORDERS_BLEND = 1`).
- **2 commandes ou plus :** utilisation de « N'oubliez pas… » (`MIN_ORDERS_HISTORY = 2`).

Ces seuils sont déduits de la courbe d'évaluation. Le seuil de deux commandes reste le moins solide statistiquement.

Le recommandeur « Recommended for you » a été développé séparément. Son intégration dans la stratégie `history` du cold start doit être vérifiée avant de considérer cette stratégie comme intégrée.

### Limites

- La popularité et le filtre d'allergènes utilisés ici sont des versions locales provisoires : ils doivent être remplacés par le module `popular` et par `safety.py`, afin de disposer d'une seule règle de sécurité dans le projet.
- Un champ `allergens` vide dans le catalogue est traité comme « aucun allergène ». Cette interprétation a été contrôlée en recherchant dans les noms de produits des aliments contenant normalement un allergène (aucun cas trouvé), mais elle ne repose pas sur une source officielle. Le sujet exige qu'un allergène inconnu ne soit jamais considéré comme sûr : cette règle doit être confirmée et appliquée de la même façon dans `safety.py`.
- L'intégration de « Recommended for you » dans la stratégie `history` n'est pas confirmée ; la courbe devra être réévaluée si cette intégration modifie le pipeline.
- Deux cents villageois sont utilisés par tirage : les écarts d'environ un point ne sont pas suffisamment fiables pour établir une différence nette.
- La cible est la dernière commande dans tous les cas. Prédire la commande `n + 1` constituerait une autre mesure, également défendable.

## 7. Synthèse des approches et choix

| Fonctionnalité | Approche retenue | Résultat clé | Justification |
|---|---|---|---|
| Produits tendance et habituels | À compléter par P1 | | |
| Racheter un produit | Gradient boosting, seuil de confiance de 0,7 | Precision@5 de 0,7915 contre 0,7715 pour la baseline « récente » | Dépasse les baselines ; entraînement environ 3,4 fois plus rapide que la forêt aléatoire ; modèle de 718 Ko |
| Produits similaires | Approche combinée (`blend`) : texte + numérique + sous-catégorie | Résultats qualitativement plus cohérents sur les trois exemples testés | Combine des signaux complémentaires ; TF-IDF seul peut ne retourner aucun résultat après suppression des doublons et application du seuil minimal |
| Recommandations personnalisées | Item-kNN pour la pertinence ; SVD hybride pour la couverture | Item-kNN : Precision@5 de 0,0355 ; SVD hybride : couverture de 0,4052 | Compromis explicite entre pertinence des recommandations et diversité du catalogue |
| Démarrage à froid | Préférences déclarées (0 commande), habitudes (1 commande), « N'oubliez pas… » (2 commandes ou plus) | Precision@5 de 0,163 sans commande à environ 0,62 avec 10 commandes | Seuils de bascule déduits de la courbe ; seules les préférences déclarées sont utilisées |

## 8. Performances

### Mesures de la fonctionnalité « N'oubliez pas… »

Machine de test : AMD Ryzen 7 7730U, 14 Go de mémoire, Linux, Python 3.12.

| Mesure | Valeur |
|---|---|
| Taille du modèle sauvegardé | 718 Ko |
| Entraînement du gradient boosting (comparaison, sur le jeu d'entraînement) | 3,8 s |
| Chargement des commandes et calcul des variables de tous les villageois | 0,9 s, une seule fois au démarrage de l'API |
| Une requête « N'oubliez pas… » pour un villageois | 15 ms |

Aucune optimisation spécifique n'a été nécessaire pour cette fonctionnalité dans les conditions de test.

### Mesures des recommandations personnalisées

Les mesures issues du script de comparaison sont les suivantes :

| Mesure | Item-kNN | SVD |
|---|---:|---:|
| Temps d'entraînement collaboratif | 0,198 s | 0,265 s |
| Temps moyen d'évaluation par villageois (modèle collaboratif seul) | 1,971 ms | 2,734 ms |
| Temps moyen d'évaluation par villageois (modèle hybride) | 6,290 ms | 6,499 ms |

Le modèle de contenu a été entraîné en environ 1,365 s.

Ces temps correspondent au script de comparaison des modèles. Ils ne constituent pas une mesure de la latence HTTP de l'API complète.

### API — mesures actuelles

Mesures réalisées sur l'API FastAPI locale (`127.0.0.1:8000`), après trois requêtes d'échauffement et trente requêtes mesurées par endpoint.

| Endpoint | Latence serveur moyenne | Médiane | P95 |
|---|---:|---:|---:|
| `GET /recommendations/similar` | 5,41 ms | 5,10 ms | 7,40 ms |
| `POST /search/rerank` | 4,08 ms | 4,00 ms | 5,40 ms |

Mémoire du processus API (mesure instantanée) :
- RAM utilisée (Working Set) : 221,14 MB.
- Mémoire privée : 920,79 MB.

**Limites :** ces résultats décrivent la version actuelle. Aucune mesure de référence antérieure n'ayant été réalisée dans les mêmes conditions, ils ne permettent pas de quantifier un gain avant/après optimisation. La mémoire est une mesure instantanée, et non un pic.

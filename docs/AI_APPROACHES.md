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

### Égalités de score

Quand plusieurs produits ont exactement le même score (cas fréquent : des produits aux variables identiques), l'ordre entre eux doit être fixé, sinon le résultat dépend de l'ordre des lignes. Pour « N'oubliez pas… », les égalités sont départagées par `rank_candidates` : récence (`share_last5`), nombre d'achats, puis identifiant produit. Pour les baselines, elles le sont par l'identifiant produit. Un test automatisé (`tests/test_buy_again.py`) vérifie que le classement ne dépend plus de l'ordre des lignes.

Deux mesures motivent cette règle : avec la même régression logistique et les mêmes données, la precision@5 variait de 0,7767 à 0,7784 selon l'ordre des lignes ; et une baseline locale (classement par `share_last5`) est passée de 0,7715 à 0,7804 en changeant seulement la règle de départage. Cela donne un ordre de grandeur de l'incertitude : un écart d'environ un point entre deux approches ne doit pas être interprété comme une différence établie.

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

Cette fonction ne demande aucun apprentissage. C'est la **référence** que toutes les autres fonctions doivent battre. Code : `recommenders/popular.py` et `recommenders/usual.py`, avec le filtre commun `safety.py` et les raisons `reasons.py`. Comparaison : `scripts/compare_baseline.py` et `notebooks/02_baseline.ipynb`. Résultats bruts : `reports/baseline_comparison.csv` et `reports/baseline_half_life.csv`.

### Variantes comparées

| Fonction | Variante | Score d'un produit | Raison affichée |
|---|---|---|---|
| Populaires sur l'île | `purchases` | nombre de commandes qui contiennent le produit (une ligne compte une fois, quelle que soit la quantité) | « Populaire sur l'île » |
| Populaires sur l'île | `distinct_villagers` | nombre de villageois différents qui l'ont acheté | « Acheté par 451 villageois » |
| Vos habituels | `frequency` | nombre de commandes **du villageois** qui contiennent le produit | « Dans 8 de vos 10 dernières commandes » |
| Vos habituels | `recency` | idem, chaque commande pondérée par 0,5^(âge / 30 jours) ; l'âge est compté depuis la dernière commande du villageois dans le train | idem, ou « Vous l'avez déjà acheté 4 fois » |

Les deux fonctions acceptent une catégorie ou un rayon (`category="Bakery"`) pour la popularité. Toutes les variantes passent par le filtre de sécurité quand le villageois a déclaré des allergies ou des régimes : on prend alors les produits suivants dans le classement.

### Résultats (k = 5, même protocole, 989 villageois)

| Variante | Filtre de sécurité | precision@5 | recall@5 | ndcg@5 | couverture | ms / villageois |
|---|---|---|---|---|---|---|
| Populaires / `purchases` | non | 0,1652 | 0,0437 | 0,1711 | 0,0056 | 0,03 |
| Populaires / `distinct_villagers` | non | 0,1468 | 0,0399 | 0,1550 | 0,0056 | 0,03 |
| Habituels / `frequency` | non | 0,7575 | 0,2185 | 0,7700 | 0,5681 | 0,28 |
| Habituels / `recency` | non | **0,7858** | **0,2276** | **0,7940** | 0,5815 | 0,29 |
| Populaires / `purchases` | oui | 0,1670 | 0,0438 | 0,1736 | 0,0190 | 1,16 |
| Populaires / `distinct_villagers` | oui | 0,1462 | 0,0394 | 0,1570 | 0,0190 | 1,10 |
| Habituels / `frequency` | oui | 0,7385 | 0,2120 | 0,7541 | 0,6016 | 1,40 |
| Habituels / `recency` | oui | **0,7707** | **0,2224** | **0,7815** | 0,6094 | 1,33 |

Avec « filtre = oui », chaque villageois reçoit la liste filtrée selon **ses** allergies et régimes déclarés, comme en production, avec la règle d'équipe du 04/12 sur les champs allergènes vides (DECISIONS.md). La ligne « Populaires / `purchases` / non » est identique au score de référence de la section 1. Les résultats à k = 10 sont dans `reports/baseline_comparison.csv` (habituels / `recency` : precision@10 0,7332, recall@10 0,4128, ndcg@10 0,7636).

### Choix de la demi-vie (validation)

La demi-vie de la variante `recency` est choisie sur une **validation** : la dernière commande du train est cachée. Le test n'est regardé qu'après, pour contrôle.

| Demi-vie (jours) | 7 | 15 | **30** | 60 | 90 | 180 |
|---|---|---|---|---|---|---|
| ndcg@5 validation | 0,7616 | 0,7782 | **0,7858** | 0,7857 | 0,7850 | 0,7798 |
| ndcg@5 test (contrôle) | 0,7735 | 0,7847 | **0,7940** | 0,7904 | 0,7900 | 0,7822 |

**30 jours** donne le meilleur score sur la validation, avec un plateau de 30 à 90 jours. C'est cohérent avec les données : un villageois commande en moyenne tous les 11,5 jours, donc 30 jours représentent environ ses 3 dernières commandes.

### Lecture

- **Les habituels écrasent les populaires** (precision@5 0,786 contre 0,165) : en épicerie, on rachète les mêmes produits. C'est pour cela que cette fonction est la baseline.
- **La récence améliore la fréquence seule** de +2,8 points de precision@5 : ce qu'un villageois achète en ce moment compte plus que ce qu'il achetait il y a six mois.
- **Pour la popularité, le nombre d'achats est meilleur que le nombre de villageois distincts** pour prédire la commande suivante (ndcg@5 0,171 contre 0,155). La popularité utile suit la fréquence de rachat.
- **Le filtre de sécurité coûte 1,5 point** de precision@5 aux habituels. Il retire des aliments que les villageois allergiques achètent vraiment, mais dont le champ allergènes est vide, donc inconnu ; les produits d'entretien, d'hygiène et pour animaux restent proposés (règle d'équipe du 04/12, DECISIONS.md). C'est le prix de la règle du sujet ; il est assumé. Pour la popularité, le filtre n'a aucun coût, car la même liste ne convenait pas à tout le monde.
- **Couverture** : la popularité propose presque la même liste à tout le monde (5 produits sans filtre, environ 2 % du catalogue avec). Les habituels sont propres à chaque villageois (environ 58 %).
- **Performance** : aucune phase d'entraînement (calcul des scores en moins d'une seconde) et moins de 1,5 ms par villageois, filtre compris. Le filtre de la popularité ne vérifie que le haut du classement, par paquets de 50 : un appel pour un villageois allergique est passé de 81 ms à 5,7 ms, avec le même résultat.

### Choix

- **« Vos habituels » : fréquence + récence (30 jours).** C'est la meilleure variante, et c'est **la baseline que les autres fonctions doivent battre** : precision@5 0,7858 et ndcg@5 0,7940 sans filtre. Elle est plus forte que les baselines provisoires de la section 3 (« récente », 0,7715).
- **« Populaires sur l'île » : nombre d'achats** pour le classement. La variante « villageois distincts » reste disponible pour l'affichage (`by="distinct_villagers"`), car sa raison (« Acheté par 451 villageois ») est plus parlante. Le choix d'affichage est à faire avec l'équipe Web.

### Limites

- Les mesures portent sur une seule commande de test par villageois, sans plusieurs tirages : des écarts de moins d'un point ne sont pas significatifs. C'est le cas de 30 contre 60 ou 90 jours.
- La popularité est calculée sur toute l'île et toute l'année, sans saisonnalité ni contexte : c'est une piste d'amélioration simple.
- Le coût du filtre dépend de la règle sur les champs allergènes vides, fixée en équipe le 04/12 : avec l'ancienne règle stricte sur toutes les catégories, il était de 1,6 point (precision@5 0,7697).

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
| Baseline « usuels », fréquence | `usual.py`, `fit_usual(train, "frequency")` : nombre de commandes contenant le produit |
| Baseline « usuels », récence | `usual.py`, `fit_usual(train, "recency")` : une commande compte moins quand elle est ancienne (demi-vie de 30 jours) |
| Régression logistique | variables standardisées |
| Random forest | 100 arbres, profondeur 12, 50 échantillons minimum par feuille, 30 % des lignes par arbre |
| Gradient boosting | `HistGradientBoostingClassifier`, 200 itérations, taux d'apprentissage 0,1, profondeur 6 |

Les baselines sont celles du module partagé `usual.py`, calculées sur `train` uniquement ; leurs égalités sont départagées par l'identifiant produit. Contrôle croisé : la variante « fréquence » donne exactement les mêmes scores qu'un classement local par `share_all` (0,7575 / 0,2185 / 0,7700), ce qui confirme que les deux implémentations sont cohérentes.

Pour gérer le déséquilibre des classes, l'accuracy n'est pas utilisée. Les approches sont comparées avec les mêmes métriques de classement que le reste du projet. Aucun `class_weight` n'est appliqué, afin de conserver des probabilités interprétables et de donner un sens au seuil de confiance.

### Résultats (k = 5, même protocole, 989 villageois)

| Approche | Precision@5 | Recall@5 | NDCG@5 | Couverture | Entraînement |
|---|---|---|---|---|---|
| Baseline « usuels », fréquence | 0,7575 | 0,2185 | 0,7700 | 0,5681 | |
| Baseline « usuels », récence | 0,7858 | 0,2276 | 0,7940 | 0,5815 | |
| Régression logistique | 0,7826 | 0,2262 | 0,7899 | 0,5770 | 1,8 s |
| Random forest | **0,7951** | **0,2354** | **0,8018** | 0,6038 | 13,1 s |
| Gradient boosting | 0,7939 | 0,2347 | 0,7996 | 0,6060 | 3,8 s |

La forêt aléatoire et le gradient boosting battent les deux baselines « usuels », mais de peu : environ 0,9 et 0,8 point de precision@5 de plus que la meilleure (la variante « récence », 0,7858), et 0,8 et 0,6 point de ndcg@5. La régression logistique ne bat pas la baseline « usuels » en récence : elle est 0,3 point en dessous en precision@5 et 0,4 point en ndcg@5 (elle ne bat que la variante « fréquence »). Le sujet demande que le classifieur batte la baseline « usuels » : c'est le cas en moyenne pour les deux modèles à arbres, de façon marginale (voir le test de significativité ci-dessous). La baseline est forte parce que 88 % des achats sont des rachats : un simple classement par habitude fait déjà l'essentiel.

Ces écarts sont inférieurs à un point, du même ordre que la sensibilité aux égalités de score (section 1 : un classement local passe de 0,7715 à 0,7804 selon la règle de départage). Pour savoir s'ils sont réels, `scripts/significance_buy_again.py` calcule un bootstrap apparié sur les 989 villageois (2000 rééchantillonnages, mêmes villageois tirés pour toutes les comparaisons) :

| Comparaison (precision@5) | Écart moyen | Intervalle à 95 % |
|---|---|---|
| Gradient boosting contre « usuels » (récence) | +0,0081 | [−0,0008 ; +0,0172] |
| Random forest contre « usuels » (récence) | +0,0093 | [+0,0004 ; +0,0188] |
| Régression logistique contre « usuels » (récence) | −0,0032 | [−0,0087 ; +0,0020] |
| Gradient boosting contre random forest | −0,0012 | [−0,0065 ; +0,0044] |

Seul l'écart de la forêt aléatoire exclut zéro, et de justesse (borne basse à +0,0004). L'écart du gradient boosting, le modèle retenu, contient zéro : son avantage sur la baseline « usuels » n'est pas établi. La régression logistique n'est pas distinguable de la baseline, ni le gradient boosting de la forêt. Cette mesure ne prend en compte que le hasard de l'échantillon de villageois : elle ignore la sensibilité aux égalités de score, la coupure train / test unique et la comparaison de trois modèles sur le même jeu de test.

Conclusion honnête : le gradient boosting fait mieux en moyenne que la baseline « usuels » (+0,8 point de precision@5), mais nous ne pouvons pas affirmer qu'il la bat de façon établie.

La couverture a peu de signification pour cette fonctionnalité, puisque seuls des produits déjà achetés peuvent être recommandés. Elle est donnée à titre indicatif.

### Seuil de confiance

Le sujet demande de ne pas proposer un produit lorsque la confiance du modèle est insuffisante. Le seuil est choisi sur une **validation interne** (la dernière commande du jeu d'entraînement est masquée), puis confirmé sur le test. Le jeu de test n'est donc jamais utilisé pour choisir le seuil.

| Seuil | Produits proposés / villageois (validation) | Villageois avec au moins une suggestion (validation) | Précision des produits proposés (validation) | Précision (test) |
|---|---|---|---|---|
| 0,0 et 0,3 | 4,99 | 100 % | 0,797 | 0,796 |
| 0,4 | 4,99 | 100 % | 0,798 | 0,795 |
| 0,5 | 4,88 | 98,4 % | 0,804 | 0,805 |
| 0,6 | 4,82 | 98,3 % | 0,806 | 0,808 |
| **0,7** | **4,54** | **95,9 %** | **0,810** | **0,815** |
| 0,8 | 2,95 | 80,7 % | 0,829 | 0,832 |

La précision augmente avec le seuil et les résultats de validation et de test diffèrent de moins d'un point. La probabilité du modèle exprime donc une confiance relativement cohérente. Au-dessus de 0,7, la perte de couverture devient toutefois importante : environ 19 % des villageois n'ont plus aucune suggestion, pour seulement deux points de précision supplémentaires.

**Seuil retenu : 0,7** (`DEFAULT_THRESHOLD`). Son effet sur la précision moyenne reste modeste (environ 1 à 2 points par rapport à l'absence de seuil : 0,797 vers 0,810 en validation, 0,796 vers 0,815 sur le test), parce que le top 5 est déjà solide : il sert surtout de garde-fou pour les cas où le modèle est incertain.

### Choix : gradient boosting

| Critère | Forêt aléatoire | Gradient boosting |
|---|---|---|
| precision@5 / ndcg@5 | 0,7951 / 0,8018 | 0,7939 / 0,7996 |
| Entraînement | 13,1 s | 3,8 s (environ 3 fois plus rapide ; 2,7 à 3,5 fois selon les exécutions) |

L'écart de qualité est négligeable (0,001 de precision@5, intervalle à 95 % de −0,65 à +0,44 point) : aucune différence n'est établie entre les deux. Nous retenons le **gradient boosting** pour son entraînement plus rapide. Le modèle sauvegardé (`ai/models/buy_again.joblib`) pèse 718 Ko.

### Limites

- Un seul découpage train / test pour la comparaison des modèles ; pas de plusieurs tirages.
- La régression logistique ne bat pas la baseline « usuels » en récence (0,3 point en dessous, écart non significatif) ; le gain des modèles à arbres (moins d'un point) est établi de justesse pour la forêt et pas pour le gradient boosting.
- Hyperparamètres non optimisés (valeurs raisonnables par défaut).
- Aucune sécurité allergènes dans cette fonction : le filtre commun (`safety.py`) doit être appliqué après le modèle, dans l'API.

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

Dans les données : 596 villageois sur 1000 ont des catégories favorites, 104 un régime, 137 un allergène déclaré. 311 villageois n'ont aucune préférence déclarée : pour eux, le cold start repose sur la seule popularité.

La sécurité n'a aucune règle locale : elle est appliquée par le filtre commun `safety.filter_safe`, qui restreint d'abord les candidats ; le classement ne voit ensuite que des produits sûrs. Règles :

1. **Allergène déclaré : jamais recommandé**, quelle que soit la catégorie et quel que soit le score (testé).
2. **Champ allergènes vide** (règle d'équipe du 04/12, `DECISIONS.md`) : pour un villageois qui a déclaré une allergie, un champ vide signifie « inconnu », donc exclu, en `Food`, `Beverages` et `Baby`, et « ne s'applique pas », donc autorisé, en `Household`, `Personal Care` et `Pet`. Cette règle ne concerne pas un villageois sans allergie déclarée.
3. **Régimes déclarés** : le produit doit porter le label du régime (un produit `vegan` convient aussi à un régime `vegetarian` ; `gluten_free` exige aussi l'absence de gluten dans les allergènes). Les régimes ne s'appliquent qu'à `Food` et `Beverages`.
4. **Classement** : les produits des catégories favorites d'abord, puis la popularité (nombre de villageois différents ayant acheté le produit, `popular.fit_popular`), les égalités étant départagées par l'identifiant produit.

Un test vérifie que toute information non déclarée dans le dictionnaire de préférences est ignorée, et un autre que la règle des champs vides s'applique par catégorie.

### Protocole d'évaluation du cold start

Les nouveaux villageois sont simulés avec `hide_history` : pour un échantillon de villageois, on ne garde que leurs `n` premières commandes. 200 villageois sont tirés au hasard parmi les villageois évalués, avec 5 tirages différents (graines 42 à 46). La popularité et le modèle « N'oubliez pas… » sont construits **sans ces villageois**. La cible est toujours la même (la dernière commande), seule la quantité d'historique change : les points de la courbe sont comparables. La sécurité de toutes les listes (y compris les approches « popularité » et « habitudes ») est appliquée par `safety.filter_safe`, pour que les comparaisons se fassent à règle égale.

La popularité et le modèle « N'oubliez pas… » sont construits **sans les données de ces villageois**. La cible reste toujours la même (la dernière commande) ; seule la quantité d'historique disponible change. Les différents points de la courbe sont donc comparables.

### Résultats : Precision@5, moyenne de cinq tirages

| Nombre de commandes | Popularité globale | Préférences déclarées | Habitudes + préférences | N'oubliez pas (sans seuil) | Pipeline seuil 0,3 | Pipeline seuil 0,5 | Pipeline seuil 0,7 |
|---|---|---|---|---|---|---|---|
| 0 | 0,142 | 0,156 | 0,156 | 0,156 | 0,156 | 0,156 | 0,156 |
| 1 | 0,142 | 0,156 | 0,399 | 0,399 | 0,399 | 0,399 | 0,399 |
| 2 | 0,142 | 0,156 | 0,456 | **0,519** | 0,519 | 0,470 | 0,457 |
| 3 | 0,142 | 0,156 | 0,522 | 0,549 | 0,549 | 0,549 | 0,533 |
| 5 | 0,142 | 0,156 | 0,562 | 0,571 | 0,572 | 0,569 | 0,568 |
| 10 | 0,142 | 0,156 | 0,609 | 0,608 | 0,608 | 0,605 | 0,604 |

Les approches « pipeline » prennent les produits dont le score dépasse le seuil de confiance du modèle, puis complètent la liste avec les habitudes et enfin les préférences.

L'écart-type de precision@5 entre les tirages est d'environ 0,009 à 0,024 selon les cas. Une différence n'est donc fiable que si elle dépasse nettement cet ordre de grandeur.

### Interprétation

- **n = 0** : les préférences déclarées font un peu mieux que la popularité seule (0,156 contre 0,142). L'écart est du même ordre que l'écart-type (0,009 et 0,014) : léger gain, à confirmer avec plus de tirages.
- **n = 1** : les habitudes et le classifieur donnent le même résultat (0,399). Avec une seule commande, le classifieur ne fait pas mieux qu'un simple classement par fréquence.
- **n = 2** : le classifieur est nettement devant les habitudes (0,519 contre 0,456, soit 6,3 points pour un écart-type de 0,016 à 0,019). C'est l'écart le mieux établi de la courbe.
- **n = 3** : le classifieur est devant de 2,7 points (0,549 contre 0,522) pour un écart-type d'environ 0,02 : indicatif, non concluant.
- **n ≥ 5** : les écarts sont inférieurs à un point (0,571 contre 0,562 à n = 5, 0,608 contre 0,609 à n = 10) : dans le bruit, nous ne concluons rien.
- **Seuil de confiance** : à n = 2, les seuils 0,5 et 0,7 coûtent environ 4,9 et 6,2 points par rapport à l'absence de seuil (0,470 et 0,457 contre 0,519) ; à n = 3, le seuil 0,7 coûte 1,6 point (0,533 contre 0,549). Le modèle, entraîné surtout sur de longs historiques, semble sous-estimer sa confiance avec peu de commandes et se tait, alors que les habitudes qui complètent la liste sont moins bonnes. Cette mesure complète toujours la liste, donc elle ne récompense pas le silence : l'intérêt du seuil se voit dans l'interface, où « N'oubliez pas… » ne s'affiche que si le modèle est sûr.
- **Effet de la règle d'équipe sur les champs vides** : par rapport à une exécution précédente qui traitait un champ vide comme « aucun allergène », les scores ont baissé d'environ un à deux points (par exemple 0,163 vers 0,156 à n = 0, 0,420 vers 0,399 à n = 1), très probablement parce que les villageois allergiques ne voient plus les aliments au champ vide (cause non isolée : la popularité et le filtre ont été remplacés en même temps par ceux des modules partagés). Les conclusions ci-dessus ne changent pas.

### Choix

Seuils de bascule : **1 commande** (habitudes) et **2 commandes** (« N'oubliez pas… »), déduits de la courbe (`MIN_ORDERS_BLEND = 1`, `MIN_ORDERS_HISTORY = 2`). Le seuil de 2 commandes est le mieux étayé : l'écart avec les habitudes est plusieurs fois supérieur à l'écart-type. À 1 commande, les deux approches sont à égalité : le choix des habitudes y est celui de la simplicité.

- **1 commande :** utilisation des habitudes (`MIN_ORDERS_BLEND = 1`).
- **2 commandes ou plus :** utilisation de « N'oubliez pas… » (`MIN_ORDERS_HISTORY = 2`).

Ces seuils sont déduits de la courbe d'évaluation. Le seuil de deux commandes reste le moins solide statistiquement.

- La popularité (`popular.fit_popular`) et la sécurité (`safety.filter_safe`) viennent des modules partagés : il n'y a plus de règle locale.
- La règle d'équipe sur les champs allergènes vides (inconnu pour l'alimentaire, sans objet pour le reste) est une décision d'équipe, pas une information du catalogue : un villageois allergique ne reçoit aucun aliment au champ vide, ce qui réduit ses candidats.
- « Recommended for you » n'est pas encore dans la stratégie `history` ; la courbe est à refaire une fois branché.
- 200 villageois par tirage : les écarts d'environ un point ne sont pas fiables.
- Le seuil de confiance unique (0,7) a été choisi sur des historiques longs ; pour 2 à 3 commandes, il coûte de la précision dans cette mesure. Un seuil plus bas pour les petits historiques est une piste, non implémentée.
- La cible est la dernière commande dans tous les cas ; prédire la commande `n + 1` serait une autre mesure, également défendable.

### Limites

- La popularité et le filtre d'allergènes utilisés ici sont des versions locales provisoires : ils doivent être remplacés par le module `popular` et par `safety.py`, afin de disposer d'une seule règle de sécurité dans le projet.
- Un champ `allergens` vide dans le catalogue est traité comme « aucun allergène ». Cette interprétation a été contrôlée en recherchant dans les noms de produits des aliments contenant normalement un allergène (aucun cas trouvé), mais elle ne repose pas sur une source officielle. Le sujet exige qu'un allergène inconnu ne soit jamais considéré comme sûr : cette règle doit être confirmée et appliquée de la même façon dans `safety.py`.
- L'intégration de « Recommended for you » dans la stratégie `history` n'est pas confirmée ; la courbe devra être réévaluée si cette intégration modifie le pipeline.
- Deux cents villageois sont utilisés par tirage : les écarts d'environ un point ne sont pas suffisamment fiables pour établir une différence nette.
- La cible est la dernière commande dans tous les cas. Prédire la commande `n + 1` constituerait une autre mesure, également défendable.

Lignes complétées pour « Trending and usual products », « Buy it again » et « Cold start » ; les autres restent à compléter.

| Fonctionnalité | Approche retenue | Résultat clé | Justification |
|---|---|---|---|
| Trending and usual products | Habituels : fréquence + récence (demi-vie 30 jours) ; populaires : nombre d'achats | Habituels : precision@5 0,7858, ndcg@5 0,7940 (0,7707 / 0,7815 avec filtre) ; populaires : precision@5 0,1652 | Meilleure variante sur le même protocole ; demi-vie choisie sur validation ; aucun entraînement, moins de 1,5 ms par villageois |
| Buy it again | Gradient boosting, seuil de confiance 0,7 | precision@5 0,7939 contre 0,7858 pour la baseline « usuels » (récence) | Meilleur en moyenne que la baseline (+0,8 point), écart non établi statistiquement (l'intervalle à 95 % contient 0) ; qualité équivalente à la forêt, entraînement environ 3 fois plus rapide ; modèle de 718 Ko |
| Similar products | À compléter | | |
| Recommended for you | À compléter | | |
| Cold start | Préférences déclarées (0 commande), habitudes (1), « N'oubliez pas… » (2 ou plus) | precision@5 de 0,156 sans commande à environ 0,61 avec 10 commandes | Seuils de bascule déduits de la courbe ; seules les préférences déclarées sont utilisées |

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

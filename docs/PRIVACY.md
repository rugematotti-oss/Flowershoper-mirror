# PRIVACY.md — Données personnelles et RGPD

## 1. Data register

| Donnée | Finalité | Base légale | Stockage | Conservation | Accès |
|---|---|---|---|---|---|
| Identifiant villageois (`V-xxxx`) | Identifier le compte, associer le panier et les recommandations | Exécution du contrat | Cookie `fs.session` (HttpOnly, signé HMAC) + localStorage | Durée de la session navigateur | Villageois uniquement (via cookie) |
| Rôle (`villager` / `nook`) | Contrôle d'accès au back-office | Exécution du contrat | Déduit par le serveur du cookie `fs.session` signé (jamais d'un cookie modifiable) | Durée de la session | Serveur uniquement |
| Panier | Mémoriser les articles entre les visites | Intérêt légitime (confort) | localStorage `fs.cart.<id>` (côté client uniquement) | Jusqu'à vidage manuel ou effacement | Villageois uniquement (local) |
| Préférences déclarées (régimes, allergènes, catégories favorites) | Filtrer les recommandations non sûres | Consentement (personnalisation) | SQLite `villagers` + localStorage `fs.prefs` | Jusqu'à effacement demandé | Villageois + équipe Nook (back-office pseudonymisé) |
| Préférences UI (textSize, contraste, motion, vue simple) | Confort d'utilisation | Intérêt légitime | localStorage `fs.prefs` (local uniquement) | Jusqu'à effacement navigateur | Villageois uniquement (local) |
| Consentements (`personalization`, `analytics`) | Savoir quels événements peuvent être envoyés | Obligation légale | localStorage `fs.consent` (un choix par villageois) | Jusqu'à retrait | Villageois uniquement (local) |
| Événements de navigation et d'achat (ex. `product_viewed`, `cart_item_added`) | Alimenter le système de recommandation | Consentement (personnalisation) | SQLite `tracked_events` | 12 mois glissants (prévu) | Équipe Nook (pseudonymisé), API IA |
| Événements d'usage (`feature_used`) | Analytique produit | Consentement (analytique) | SQLite `tracked_events` | 12 mois glissants (prévu) | Équipe Nook (pseudonymisé) |
| Commandes confirmées (`confirmed_orders`, `order_lines`) | Exécution de la commande, comptabilité | Exécution du contrat | SQLite `confirmed_orders` + `order_lines` | 10 ans (obligation légale) | Équipe Nook |
| Token Stripe (`stripe_event_id`) | Idempotence des webhooks | Exécution du contrat | SQLite `processed_webhooks` | 90 jours (prévu) | Serveur uniquement |

## 2. Minimization

Données choisies de ne pas collecter :

| Donnée | Raison |
|---|---|
| Adresse e-mail ou numéro de téléphone | La connexion se fait par identifiant seul ; aucun moyen de communication n'est requis |
| Mot de passe villageois | Authentification sans mot de passe : hors périmètre d'évaluation |
| Adresse postale | Pas de livraison physique dans ce projet |
| Données de paiement (numéro de carte, CVV) | Entièrement gérées par Stripe ; le serveur ne les voit jamais |
| Comportement inféré (ex. déduire une allergie depuis les achats) | Interdit par le contrat d'interface : seules les préférences déclarées sont utilisées |
| Localisation géographique | Inutile pour les recommandations |

## 3. Consents

Deux consentements distincts, demandés par un bandeau à la première visite après la connexion (« Tout refuser », « Enregistrer mes choix », « Tout accepter » ; rien n'est coché par défaut et aucun événement n'est envoyé avant la réponse) :

| Consentement | Quand demandé | Ce que ça permet | Si refusé |
|---|---|---|---|
| **Personnalisation** | Première ouverture de la boutique | Envoyer événements `cart_item_added`, `cart_item_removed`, `product_viewed`, `search_performed`, `suggestion_*` à l'IA ; améliorer les recommandations personnelles | Seuls les produits populaires de l'île sont suggérés (cold start) |
| **Analytique** | Première ouverture de la boutique | Envoyer événements `feature_used` ; mesurer l'usage de la boutique | Aucun événement d'analytique envoyé ; navigation non tracée |

Stockage : objet JSON `{ "V-0042": {personalization: bool, analytics: bool, updated_at} }` dans localStorage `fs.consent`, un choix par villageois connecté sur l'appareil. Clé lisible uniquement par le navigateur du villageois ; aucune copie côté serveur.

Retrait : page « Mes préférences » → section Confidentialité → décocher le consentement. Effet immédiat : les événements de ce type ne sont plus envoyés, y compris ceux encore en attente d'envoi. Les événements déjà stockés ne sont pas rétroactivement supprimés (prévu dans une prochaine version).

Les données nécessaires à l'exécution d'une commande (panier, identifiant, commande, paiement) ne dépendent d'aucun consentement : leur base légale est l'exécution du contrat.

## 4. Pseudonymization and roles

Les villageois sont identifiés dans le back-office uniquement par leur identifiant `V-xxxx` (pas de nom réel). Noms et espèces Animal Crossing sont affichés dans la boutique mais ne sont pas stockés en base (mapping statique dans `villager-names.js`).

| Rôle | Comment y accéder | Ce qu'il peut voir |
|---|---|---|
| **Villageois** | Cookie `fs.session` signé (après connexion) | Ses propres données uniquement : panier, préférences, page « Mes données » |
| **Équipe Nook** | Cookie `fs.session` signé pour l'identifiant `NOOK`, posé uniquement après le code secret ; vérifié par le serveur sur chaque route `/api/backoffice/*` et pour la salle Socket.IO `backoffice` | Back-office complet : données pseudonymisées de tous les villageois, flux d'événements, stats de ventes, recommandations |

Le back-office affiche les identifiants `V-xxxx`, jamais les noms des villageois.

## 5. Villagers' rights

**Droit d'accès** : page « Mes données » (`/mes-donnees`) — le villageois voit ses préférences déclarées, ses produits les plus achetés (depuis l'historique CSV), et les événements collectés depuis son consentement.

**Droit à l'effacement** : bouton « Effacer toutes mes données » dans la page « Mes données » :
1. `DELETE /api/mydata` → supprime toutes les lignes de `tracked_events` pour ce `villager_id`
2. Appel `DELETE /villagers/{id}` à l'API IA → l'IA oublie ce villageois
3. Déconnexion immédiate (cookies effacés)
4. Les données de commandes confirmées (`confirmed_orders`) sont conservées 10 ans pour obligation comptable ; elles ne sont pas effacées

**Ce qui n'est pas encore implémenté** : effacement rétroactif du localStorage du navigateur (panier, préférences UI, consentements) — le villageois doit le faire lui-même via les paramètres du navigateur.

## 6. Data shared with third parties

| Tiers | Données envoyées | Pourquoi | Base légale |
|---|---|---|---|
| **Stripe** | Montant total, description des articles (nom produit + quantité), identifiant villageois en metadata | Exécution du paiement | Exécution du contrat |
| **Stripe** | Signature de webhook (côté serveur uniquement, jamais de données personnelles dans le webhook entrant) | Vérification de l'authenticité | Exécution du contrat |
| **API IA (locale)** | Identifiant villageois, préférences déclarées, identifiants des produits consultés | Générer des recommandations personnalisées | Consentement (personnalisation) |

Stripe ne reçoit jamais l'adresse du villageois ni son nom réel (utilisation d'identifiants pseudonymisés). L'API IA tourne en local et ne contacte aucun service externe.

## 7. GDPR compliance

| Principe | Application |
|---|---|
| **Licéité** | Chaque traitement a une base légale explicite (contrat, consentement, intérêt légitime, obligation légale) |
| **Limitation des finalités** | Les données d'achat ne sont pas utilisées pour inférer des conditions de santé ; seules les préférences déclarées alimentent l'IA |
| **Minimisation** | Pas d'e-mail, pas de mot de passe, pas d'adresse postale, pas de données de carte |
| **Exactitude** | Les préférences déclarées sont modifiables à tout moment dans « Mes préférences » |
| **Conservation** | Événements : 12 mois prévus ; commandes : 10 ans ; webhooks : 90 jours (politiques à implémenter) |
| **Sécurité** | Cookie de session HttpOnly + SameSite=Lax, signé HMAC-SHA256 (`SESSION_SECRET`) ; communication HTTPS avec Stripe ; base SQLite locale non exposée |
| **Droits des personnes** | Page « Mes données » : accès + effacement opérationnels |

## 8. Known limits

- Pas de politique de conservation automatique (purge des événements après 12 mois non implémentée).
- Connexion villageois sans mot de passe : n'importe qui peut choisir n'importe quel villageois (le cookie signé empêche seulement de forger une session ou le rôle Nook).
- L'effacement ne couvre pas les données de commandes Stripe (conservées chez Stripe selon leurs propres règles).
- Pas de registre de traitements formalisé au format CNIL.

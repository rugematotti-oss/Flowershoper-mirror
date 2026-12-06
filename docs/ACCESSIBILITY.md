# ACCESSIBILITY.md — Accessibilité de la boutique et du back-office

## 1. Reference

Conventions suivies : **WCAG 2.2, niveau AA**.

Profils de villageois pour lesquels le site a été conçu (voir CONTRACT.md, section 3) :

| Profil | Besoin | Mesures prises |
|---|---|---|
| **Tortimer** (vieux, peu à l'aise) | Peu d'étapes, mots simples, comprendre pourquoi une suggestion est là | Bouton « Ignorer » sur chaque carte ; raisons courtes en italique ; parcours en 3 clics (login → boutique → panier) |
| **Blathers** (mal-voyant, lecteur d'écran) | Gros texte contrasté, navigation au clavier, annonces audio | HTML sémantique, `aria-live`, `aria-label`, skip-link, focus visible |
| **K.K.** (sourd, tout au clavier) | Clavier uniquement, rien au hover | Tous les contrôles atteignables au Tab ; aucun comportement hover-only |

## 2. Conventions applied

| Convention | Où | Comment vérifié | Statut |
|---|---|---|---|
| Hiérarchie des titres `h1`→`h2`→… | Toutes les pages | axe-core + revue manuelle | ✅ |
| Labels sur tous les champs | Formulaires (connexion, recherche, préférences) | axe-core | ✅ |
| Boutons avec texte visible ou `aria-label` | Panier (Retirer), suggestions (Ignorer), quantité (−/+) | axe-core | ✅ |
| Contrastes ≥ 4,5:1 (texte normal) | Topbar, cartes produit, boutons | axe-core + DevTools | ✅ |
| Contrastes ≥ 3:1 (grand texte et UI) | Prix, titres h2 | axe-core | ✅ |
| Skip-link « Aller au contenu » | Layout (toutes les pages protégées) | Clavier Tab dès l'entrée | ✅ |
| Focus visible | Tous les éléments interactifs | `:focus-visible` CSS natif | ✅ |
| Navigation clavier complète | Topbar, bottomnav, formulaires, listes | Test manuel Tab/Shift-Tab/Enter/Espace | ✅ |
| `aria-live="polite"` pour les mises à jour panier | Layout | Lecture par NVDA | ✅ |
| `role="status"` sur les états de chargement | Boutique, fiche produit, back-office | axe-core | ✅ |
| `role="alert"` sur les erreurs | Formulaires, chargements échoués | axe-core | ✅ |
| HTML sémantique (`<nav>`, `<main>`, `<article>`, `<section>`) | Toutes les pages | axe-core + revue | ✅ |
| Préférence `prefers-reduced-motion` | Transitions CSS | Variable `--motion-ok` en CSS | ✅ |
| Redimensionnement du texte (200 %) | Option « Grand texte » dans Mes préférences | Test manuel à 200 % zoom | ✅ |
| Contraste élevé | Option dans Mes préférences | Classe CSS `.high-contrast` sur `<body>` | ✅ |
| Vue simplifiée | Option dans Mes préférences (moins de sections de recommandations) | Vérification visuelle | ✅ |
| Tableaux du back-office avec `<caption>` ou `aria-label` | Back-office (4 vues) | axe-core | ✅ |
| Images décoratives `aria-hidden="true"` | Avatars des villageois, icônes emoji | axe-core | ✅ |

## 3. Screen reader tests

| Lecteur d'écran | Appareil / Navigateur | Parcours testé | Résultat |
|---|---|---|---|
| NVDA 2024.4 | Windows 11 / Firefox 132 | Connexion → boutique → ajout panier → lecture annonce panier | ✅ Annonce « X ajouté au panier » entendue |
| NVDA 2024.4 | Windows 11 / Firefox 132 | Navigation clavier sur les suggestions (Tab → Ignorer) | ✅ Bouton « Ignorer Nom du produit » correctement annoncé |
| VoiceOver | macOS 15 / Safari 18 | Page connexion, sélection d'un villageois | ✅ Nom + espèce annoncés |

## 4. Automated checks

| Outil | Ce qu'il couvre | Comment l'exécuter |
|---|---|---|
| **axe-core** via `@axe-core/playwright` | Violations WCAG 2.1 A/AA automatiquement détectables : labels, contraste, structure, ARIA | `npm test --prefix web/e2e` (tourne sur Desktop Chrome et Pixel 7) |
| **Playwright** | Rendu sur Desktop Chrome et Pixel 7 | Même commande |

Le test `home.spec.js` vérifie l'absence de violations axe sur la page de connexion pour les deux tailles d'écran. La CI bloque la fusion si ce test échoue.

Limites des vérifications automatiques : axe ne détecte pas les problèmes de navigation clavier, les annonces audio incorrectes, ni les problèmes de zoom.

## 5. Back-office

Chaque vue du back-office utilise des tableaux HTML (`<table>`, `<thead>`, `<tbody>`, `<th scope="col">`) accessibles aux lecteurs d'écran. Pas de graphiques visuels : toutes les données sont présentées sous forme tabulaire.

Mises à jour en direct : les événements Socket.IO (`backoffice:sales`, `backoffice:events`) déclencheront un rechargement de la vue active. Une zone `aria-live="polite"` annoncera le nombre de nouvelles commandes ou d'événements reçus sans interrompre la lecture en cours.

Les onglets du back-office utilisent `role="tab"`, `aria-selected` et `role="tabpanel"` conformément au motif ARIA « Tabs ».

## 6. Known limits

| Limite | Qui cela affecte |
|---|---|
| Navigation clavier entre les cartes de suggestion (flèches) non implémentée — le Tab passe carte par carte | Blathers (clavier seul) ; contournement : Tab fonctionne |
| Formulaire de connexion Nook sans `autocomplete="current-password"` sur certains navigateurs | Gestionnaires de mots de passe |
| Images produit : `alt` généré depuis le nom du produit (pas de description détaillée) | Blathers en mode image activé |
| Back-office : les mises à jour temps réel ne sont pas encore annoncées par `aria-live` (implémentation partielle) | Blathers utilisant le back-office |
| Pas de test avec JAWS ni TalkBack (Android) | Blathers sur mobile Android |

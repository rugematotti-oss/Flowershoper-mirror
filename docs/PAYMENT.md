# PAYMENT.md — Paiement avec Stripe (mode test)

## 1. Provider and test mode

Fournisseur : **Stripe** (https://stripe.com), utilisé exclusivement en mode test.

Configuration :
1. Créer un compte Stripe → section « Developers » → « API keys »
2. Copier la clé publique `pk_test_...` → variable `VITE_STRIPE_PUBLISHABLE_KEY` dans `.env`
3. Copier la clé secrète `sk_test_...` → variable `STRIPE_SECRET_KEY` dans `.env`

Cartes de test utilisées :

| Carte | Numéro | Comportement |
|---|---|---|
| Paiement accepté | `4242 4242 4242 4242` | Paiement réussi instantanément |
| Carte refusée | `4000 0000 0000 0002` | Decline générique |
| Authentification 3DS | `4000 0025 0000 3155` | Demande une authentification supplémentaire |

Date d'expiration : n'importe quelle date future. CVC : n'importe quel code à 3 chiffres.

## 2. Payment flow

```
Villageois clique « Passer au paiement »
        │
        ▼
POST /api/payments/checkout
{ lines: [{product, qty}], villagerId }
        │
        ▼ (Express → Stripe API)
stripe.checkout.sessions.create({
  mode: 'payment',
  line_items: [...],           ← nom + prix + quantité de chaque article
  metadata: { villager_id, cart: JSON },  ← permet de reconstruire la commande au webhook
  success_url: /commande/succes?session_id=…,
  cancel_url: /panier
})
        │
        ▼
Navigateur reçoit { url } → window.location.href = url
        │
        ▼ (Stripe héberge le formulaire de paiement)
Villageois saisit sa carte et valide
        │
        ▼
Stripe redirige vers /commande/succes   ← AVANT le webhook
        │                               ← la commande N'EST PAS encore confirmée ici
        ▼
Stripe envoie POST /api/payments/webhook
        │
        ▼ (Express valide la signature, vérifie l'idempotence)
Commande confirmée :
  - INSERT confirmed_orders
  - INSERT order_lines
  - UPDATE products SET stock = stock - qty  (pour chaque article)
  - emit socket stock:updated
  - emit socket backoffice:sales
  - INSERT processed_webhooks (idempotence)
```

La commande n'est **confirmée** qu'à la réception du webhook `checkout.session.completed`. La page `/commande/succes` s'affiche immédiatement après la redirection Stripe, mais la confirmation réelle (stock, back-office) dépend du webhook.

## 3. Webhooks handled

| Événement Stripe | Effet sur la commande | Effet sur le stock | Mise à jour temps réel |
|---|---|---|---|
| `checkout.session.completed` | INSERT `confirmed_orders` (status=`paid`) + `order_lines` | UPDATE `products.stock` − `qty` pour chaque article ; si stock = 0, `out_of_stock = true` | `stock:updated` → tous les clients ; `backoffice:sales` → salle backoffice |

Autres événements Stripe (ex. `payment_intent.payment_failed`, `checkout.session.expired`) : reçus par la route webhook et ignorés (retournent `{received: true}` sans traitement). À implémenter dans une prochaine version pour gérer l'annulation.

## 4. Signature verification

Chaque requête webhook Stripe est signée avec `STRIPE_WEBHOOK_SECRET`.

Le serveur vérifie la signature avec `stripe.webhooks.constructEvent(req.body, sig, secret)` :
- `req.body` est le corps **brut** (Buffer) — c'est pourquoi la route webhook est montée **avant** `express.json()` dans `app.js`, avec `express.raw({ type: 'application/json' })`
- `sig` = header `Stripe-Signature`
- Si la signature est invalide → réponse `400` avec le message d'erreur Stripe
- Si la clé `STRIPE_WEBHOOK_SECRET` n'est pas configurée → réponse `503`

## 5. Duplicate events

Stripe peut renvoyer un même événement plusieurs fois (panne réseau, timeout). Le serveur garantit que chaque événement n'est traité qu'une fois via la table `processed_webhooks` :

```sql
CREATE TABLE processed_webhooks (
  stripe_event_id TEXT PRIMARY KEY,
  processed_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
```

Flux :
1. Webhook reçu avec `event.id`
2. `SELECT 1 FROM processed_webhooks WHERE stripe_event_id = ?` → si trouvé : répondre `{received: true}` sans rien faire
3. Si non trouvé : traiter la commande, puis `INSERT INTO processed_webhooks`

Le test de non-doublon : envoyer deux fois le même événement avec `stripe trigger checkout.session.completed` et vérifier qu'une seule commande est créée dans `confirmed_orders`.

## 6. Failure cases

| Cas | Comportement actuel |
|---|---|
| **Carte refusée** | Stripe affiche l'erreur sur sa page hébergée ; le villageois peut réessayer ; aucun webhook envoyé |
| **Paiement abandonné** | Le villageois clique « Annuler » → redirigé vers `/panier` via `cancel_url` ; aucune commande créée |
| **Webhook jamais reçu** | La commande reste non confirmée ; le stock n'est pas décrémenté. Sans relance automatique (Stripe tente jusqu'à 3 jours), la commande reste en suspens |
| **Stripe indisponible** | `POST /api/payments/checkout` lève une exception Stripe → réponse `500` avec le message d'erreur ; le panier est conservé |
| **Clés Stripe non configurées** | `checkout` → `503 Stripe non configuré` ; `webhook` → `503` ; message d'aide affiché dans l'UI |
| **Signature webhook invalide** | → `400 Webhook Error: …` ; aucun traitement |

## 7. Local testing

Installation de la CLI Stripe :

```bash
# Linux / macOS
curl -s https://packages.stripe.dev/api/security/keypgp | gpg --dearmor | sudo tee /usr/share/keyrings/stripe.gpg
echo "deb [signed-by=/usr/share/keyrings/stripe.gpg] https://packages.stripe.dev/stripe-cli-debian-local stable main" | sudo tee /etc/apt/sources.list.d/stripe.list
sudo apt update && sudo apt install stripe
```

Lancer la réception des webhooks locaux (dans un terminal dédié) :

```bash
stripe login   # une fois, ouvre le navigateur
stripe listen --forward-to localhost:3000/api/payments/webhook
```

La CLI affiche le `STRIPE_WEBHOOK_SECRET` à copier dans `.env` :
```
> Ready! Your webhook signing secret is whsec_xxxx (^C to quit)
```

Simuler un paiement réussi sans navigateur :

```bash
stripe trigger checkout.session.completed
```

Simuler un doublon (même event_id) :

```bash
stripe trigger checkout.session.completed
stripe trigger checkout.session.completed  # doit être ignoré
```

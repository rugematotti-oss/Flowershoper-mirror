# PAYMENT.md — Paiement avec Stripe (mode test)

## 1. Provider and test mode

À compléter. Attendu : la création du compte, les clés de test et les cartes de test utilisées.

## 2. Payment flow

À compléter. Attendu : un diagramme de séquence jusqu'à la commande confirmée, et le moment exact où elle est confirmée (à la réception du webhook).

## 3. Webhooks handled

À compléter. Attendu : pour chaque événement Stripe, son effet sur la commande, sur le stock, et la mise à jour en direct qu'il déclenche.

## 4. Signature verification

À compléter. Attendu : comment la signature est vérifiée, et ce qui se passe quand elle est invalide.

## 5. Duplicate events

À compléter. Attendu : comment un événement reçu deux fois n'est traité qu'une fois, et le test qui le prouve.

## 6. Failure cases

À compléter. Attendu : carte refusée, paiement abandonné, webhook jamais reçu, Stripe indisponible.

## 7. Local testing

À compléter. Attendu : comment les webhooks arrivent sur la machine d'un développeur (Stripe CLI, `stripe listen`).

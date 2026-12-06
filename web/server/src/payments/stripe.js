import express, { Router } from 'express';
import Stripe from 'stripe';
import { config } from '../config.js';
import { emit } from '../realtime/socket.js';

export const CHECKOUT_UNAVAILABLE =
  'Paiement indisponible : clé Stripe de test non configurée (STRIPE_SECRET_KEY dans .env).';

// clé absente ou encore la valeur d'exemple de .env.example
export function hasStripeKey(key) {
  const value = (key ?? '').trim();
  return value !== '' && value !== 'sk_test_...';
}

export function webhookRouter(db) {
  const router = Router();

  router.post('/api/payments/webhook', express.raw({ type: 'application/json' }), (req, res) => {
    if (!config.stripeSecretKey || !config.stripeWebhookSecret) {
      return res.status(503).json({ error: 'Stripe non configuré' });
    }
    const stripe = new Stripe(config.stripeSecretKey);
    const sig = req.headers['stripe-signature'];
    let event;
    try {
      event = stripe.webhooks.constructEvent(req.body, sig, config.stripeWebhookSecret);
    } catch (err) {
      return res.status(400).send(`Webhook Error: ${err.message}`);
    }

    const already = db.prepare('SELECT 1 FROM processed_webhooks WHERE stripe_event_id = ?').get(event.id);
    if (already) return res.json({ received: true });

    if (event.type === 'checkout.session.completed') {
      const session = event.data.object;
      const villagerId = session.metadata?.villager_id;
      let cart = [];
      try { cart = JSON.parse(session.metadata?.cart || '[]'); } catch {}
      const total = session.amount_total ?? 0;
      const orderId = `ORD-${Date.now()}`;

      db.prepare(
        'INSERT INTO confirmed_orders (id, villager_id, stripe_event_id, total_bells) VALUES (?, ?, ?, ?)'
      ).run(orderId, villagerId, event.id, total);

      for (const { product, qty } of cart) {
        db.prepare(
          'INSERT OR IGNORE INTO order_lines (order_id, product_id, qty, price_bells) VALUES (?, ?, ?, ?)'
        ).run(orderId, product.id, qty, product.price * qty);
        const row = db.prepare('SELECT stock FROM products WHERE id = ?').get(product.id);
        const updated = Math.max(0, (row?.stock ?? 0) - qty);
        db.prepare('UPDATE products SET stock = ? WHERE id = ?').run(updated, product.id);
        emit.stockUpdated(product.id, updated);
      }

      db.prepare('INSERT INTO processed_webhooks (stripe_event_id) VALUES (?)').run(event.id);
      emit.backofficeSales({ order_id: orderId, total_bells: total, at: new Date().toISOString() });
    }

    res.json({ received: true });
  });

  return router;
}

export function paymentsRouter(db) {
  const router = Router();

  router.post('/api/payments/checkout', async (req, res) => {
    if (!hasStripeKey(config.stripeSecretKey)) {
      return res.status(503).json({ error: CHECKOUT_UNAVAILABLE });
    }
    const stripe = new Stripe(config.stripeSecretKey);
    const { lines = [], villagerId } = req.body ?? {};
    if (!lines.length || !villagerId) return res.status(422).json({ error: 'lines et villagerId requis' });

    try {
      const session = await stripe.checkout.sessions.create({
        payment_method_types: ['card'],
        mode: 'payment',
        line_items: lines.map(({ product, qty }) => ({
          price_data: {
            currency: 'eur',
            product_data: { name: product.name },
            unit_amount: product.price,
          },
          quantity: qty,
        })),
        metadata: {
          villager_id: villagerId,
          cart: JSON.stringify(lines.map(({ product, qty }) => ({ product: { id: product.id, price: product.price }, qty }))),
        },
        success_url: `${config.clientOrigin}/commande/succes?session_id={CHECKOUT_SESSION_ID}`,
        cancel_url: `${config.clientOrigin}/panier`,
      });
      res.json({ url: session.url });
    } catch (err) {
      res.status(500).json({ error: err.message });
    }
  });

  return router;
}

// Configuration du serveur lue depuis l'environnement (fichier .env à la racine du dépôt)

import { fileURLToPath } from 'node:url';
import path from 'node:path';
import dotenv from 'dotenv';

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, '../../..');

// Charge le .env racine s'il existe (en Docker, les variables viennent de docker-compose)
dotenv.config({ path: path.join(repoRoot, '.env') });

// Valeurs utilisées partout dans le serveur
export const config = {
  port: Number(process.env.SERVER_PORT || 3000),
  clientOrigin: process.env.CLIENT_ORIGIN || 'http://localhost:5173',
  aiApiUrl: process.env.AI_API_URL || 'http://localhost:8001',
  aiTimeoutMs: Number(process.env.AI_TIMEOUT_MS || 800),
  sqlitePath: path.resolve(repoRoot, process.env.SQLITE_PATH || 'web/server/data/flowshopper.sqlite'),
  dataDir: path.resolve(repoRoot, process.env.DATA_DIR || 'data/raw'),
  stripeSecretKey: process.env.STRIPE_SECRET_KEY || '',
  stripeWebhookSecret: process.env.STRIPE_WEBHOOK_SECRET || '',
};

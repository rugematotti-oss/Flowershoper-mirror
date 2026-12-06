// Configuration du serveur lue depuis l'environnement (fichier .env à la racine du dépôt)

import { fileURLToPath } from 'node:url';
import path from 'node:path';
import dotenv from 'dotenv';

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, '../../..');

// Charge le .env racine s'il existe (en Docker, les variables viennent de docker-compose)
dotenv.config({ path: path.join(repoRoot, '.env') });

// Construit la configuration à partir d'un jeu de variables, avec des valeurs locales par défaut
export function loadConfig(env = process.env) {
  return {
    port: Number(env.SERVER_PORT || 3000),
    clientOrigin: env.CLIENT_ORIGIN || 'http://localhost:5173',
    aiApiUrl: env.AI_API_URL || 'http://localhost:8001',
    aiTimeoutMs: Number(env.AI_TIMEOUT_MS || 800),
    sqlitePath: path.resolve(repoRoot, env.SQLITE_PATH || 'web/server/data/flowshopper.sqlite'),
    dataDir: path.resolve(repoRoot, env.DATA_DIR || 'data/raw'),
    // Dossier du contrat d'interface (events.schema.json) ; copié dans l'image Docker
    contractDir: path.resolve(repoRoot, env.CONTRACT_DIR || 'contract'),
    // Délai max pour transmettre un lot d'événements à l'API IA (ms)
    aiEventsTimeoutMs: Number(env.AI_EVENTS_TIMEOUT_MS || 3000),
    stripeSecretKey: env.STRIPE_SECRET_KEY || '',
    stripeWebhookSecret: env.STRIPE_WEBHOOK_SECRET || '',
  };
}

// Configuration utilisée par le serveur
export const config = loadConfig();

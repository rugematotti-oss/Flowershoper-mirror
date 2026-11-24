// Import des CSV fournis (catalogue, villageois, commandes) dans la base SQLite — squelette

import { fileURLToPath } from 'node:url';
import { config } from '../config.js';

// Ouvre (ou crée) la base SQLite
export function openDatabase(sqlitePath) {
  throw new Error(`openDatabase(${sqlitePath}) : à implémenter`);
}

// Crée les tables (produits, villageois, commandes, lignes de commande)
export function createSchema(db) {
  throw new Error('createSchema : à implémenter');
}

// Importe chaque CSV dans sa table, avec les mêmes identifiants (V-xxxx, FS-xxxx)
export function importAll(db, dataDir) {
  throw new Error(`importAll(${dataDir}) : à implémenter`);
}

// Lancement direct : npm run db:import
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  console.log(`Import de ${config.dataDir} vers ${config.sqlitePath} : pas encore implémenté.`);
}

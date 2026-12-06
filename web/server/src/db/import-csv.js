import { fileURLToPath } from 'node:url';
import fs from 'node:fs';
import path from 'node:path';
import Database from 'better-sqlite3';
import { config } from '../config.js';

function parseLine(line) {
  const fields = [];
  let field = '';
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') { field += '"'; i++; }
      else inQuotes = !inQuotes;
    } else if (ch === ',' && !inQuotes) {
      fields.push(field);
      field = '';
    } else {
      field += ch;
    }
  }
  fields.push(field);
  return fields;
}

function parseCSV(text) {
  const lines = text.replace(/\r/g, '').trim().split('\n');
  const headers = parseLine(lines[0]);
  return lines.slice(1).filter(Boolean).map((line) => {
    const values = parseLine(line);
    return Object.fromEntries(headers.map((h, i) => [h, values[i] ?? '']));
  });
}

export function openDatabase(sqlitePath) {
  const dir = path.dirname(sqlitePath);
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
  return new Database(sqlitePath);
}

export function createSchema(db) {
  db.exec(`
    CREATE TABLE IF NOT EXISTS products (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      brand TEXT,
      category TEXT,
      subcategory TEXT,
      description TEXT,
      size TEXT,
      unit TEXT,
      price INTEGER,
      unit_price REAL,
      unit_price_basis TEXT,
      labels TEXT,
      allergens TEXT,
      stock INTEGER DEFAULT 0,
      nutriscore TEXT,
      image TEXT
    );

    CREATE TABLE IF NOT EXISTS villagers (
      id TEXT PRIMARY KEY,
      declared_diets TEXT,
      declared_allergens TEXT,
      favorite_categories TEXT
    );

    CREATE TABLE IF NOT EXISTS orders (
      order_id TEXT,
      user_id TEXT,
      order_number INTEGER,
      order_date TEXT,
      product_id TEXT,
      quantity INTEGER,
      PRIMARY KEY (order_id, product_id)
    );

    CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id);
    CREATE INDEX IF NOT EXISTS idx_orders_product ON orders(product_id);
    CREATE INDEX IF NOT EXISTS idx_products_category ON products(subcategory);

    CREATE TABLE IF NOT EXISTS confirmed_orders (
      id TEXT PRIMARY KEY,
      villager_id TEXT NOT NULL,
      stripe_event_id TEXT UNIQUE,
      total_bells INTEGER NOT NULL DEFAULT 0,
      status TEXT NOT NULL DEFAULT 'paid',
      created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS order_lines (
      order_id TEXT NOT NULL,
      product_id TEXT NOT NULL,
      qty INTEGER NOT NULL,
      price_bells INTEGER NOT NULL,
      PRIMARY KEY (order_id, product_id)
    );

    CREATE TABLE IF NOT EXISTS tracked_events (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      villager_id TEXT,
      session_id TEXT,
      payload TEXT DEFAULT '{}',
      consent TEXT,
      simulated INTEGER DEFAULT 0,
      status TEXT DEFAULT 'accepted',
      created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE INDEX IF NOT EXISTS idx_tevents_villager ON tracked_events(villager_id);
    CREATE INDEX IF NOT EXISTS idx_tevents_name ON tracked_events(name);

    CREATE TABLE IF NOT EXISTS processed_webhooks (
      stripe_event_id TEXT PRIMARY KEY,
      processed_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
  `);
}

export function importAll(db, dataDir) {
  const insert = db.transaction((rows, stmt) => { for (const r of rows) stmt.run(r); });

  const catalogPath = path.join(dataDir, 'flowshopper_catalog.csv');
  if (fs.existsSync(catalogPath)) {
    const rows = parseCSV(fs.readFileSync(catalogPath, 'utf8'));
    const stmt = db.prepare(`
      INSERT OR REPLACE INTO products (id, name, brand, category, subcategory, description, size, unit, price, unit_price, unit_price_basis, labels, allergens, stock, nutriscore)
      VALUES (@id, @name, @brand, @category, @subcategory, @description, @size, @unit, @price, @unit_price, @unit_price_basis, @labels, @allergens, @stock, @nutriscore)
    `);
    insert(rows.map((r) => ({
      id: r.id,
      name: r.name,
      brand: r.brand,
      category: r.category,
      subcategory: r.subcategory,
      description: r.description,
      size: r.size,
      unit: r.unit,
      price: Number(r.price_bells) || 0,
      unit_price: Number(r.unit_price_bells) || 0,
      unit_price_basis: r.unit_price_basis,
      labels: r.labels,
      allergens: r.allergens,
      stock: Number(r.stock) || 0,
      nutriscore: r.nutriscore,
    })), stmt);
    console.log(`  ${rows.length} produits importés`);
  }

  const usersPath = path.join(dataDir, 'flowshopper_users.csv');
  if (fs.existsSync(usersPath)) {
    const rows = parseCSV(fs.readFileSync(usersPath, 'utf8'));
    const stmt = db.prepare(`
      INSERT OR REPLACE INTO villagers (id, declared_diets, declared_allergens, favorite_categories)
      VALUES (@id, @declared_diets, @declared_allergens, @favorite_categories)
    `);
    insert(rows.map((r) => ({
      id: r.user_id,
      declared_diets: r.declared_diets,
      declared_allergens: r.declared_allergens,
      favorite_categories: r.favorite_categories,
    })), stmt);
    console.log(`  ${rows.length} villageois importés`);
  }

  const ordersPath = path.join(dataDir, 'flowshopper_orders.csv');
  if (fs.existsSync(ordersPath)) {
    const rows = parseCSV(fs.readFileSync(ordersPath, 'utf8'));
    const stmt = db.prepare(`
      INSERT OR REPLACE INTO orders (order_id, user_id, order_number, order_date, product_id, quantity)
      VALUES (@order_id, @user_id, @order_number, @order_date, @product_id, @quantity)
    `);
    insert(rows.map((r) => ({
      order_id: r.order_id,
      user_id: r.user_id,
      order_number: Number(r.order_number),
      order_date: r.order_date,
      product_id: r.product_id,
      quantity: Number(r.quantity),
    })), stmt);
    console.log(`  ${rows.length} lignes de commande importées`);
  }
}

export function ensureDatabase(sqlitePath, dataDir) {
  const db = openDatabase(sqlitePath);
  createSchema(db);
  const count = db.prepare('SELECT COUNT(*) as n FROM products').get().n;
  if (count === 0) {
    console.log('Base vide — import des CSV…');
    importAll(db, dataDir);
  }
  return db;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  console.log(`Import de ${config.dataDir} vers ${config.sqlitePath}`);
  const db = openDatabase(config.sqlitePath);
  createSchema(db);
  importAll(db, config.dataDir);
  db.close();
  console.log('Import terminé.');
}

import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  openDatabase,
  createSchema,
  importAll,
} from '../src/db/import-csv.js';

describe('import-csv', () => {
  let tempDir;
  let dataDir;
  let db;

  beforeEach(() => {
    tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'flowshopper-import-'));
    dataDir = path.join(tempDir, 'data');
    fs.mkdirSync(dataDir, { recursive: true });

    const dbPath = path.join(tempDir, 'nested', 'test.sqlite');
    db = openDatabase(dbPath);
    createSchema(db);
  });

  afterEach(() => {
    if (db) db.close();
    if (tempDir) {
      fs.rmSync(tempDir, { recursive: true, force: true });
    }
  });

  it('creates the database schema', () => {
    const tables = db.prepare(
      "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).all().map((row) => row.name);

    expect(tables).toContain('products');
    expect(tables).toContain('villagers');
    expect(tables).toContain('orders');
  });

  it('imports products, villagers and orders from CSV files', () => {
    fs.writeFileSync(
      path.join(dataDir, 'flowshopper_catalog.csv'),
      [
        'id,name,brand,category,subcategory,description,size,unit,price_bells,unit_price_bells,unit_price_basis,labels,allergens,stock,nutriscore',
        'FS-TEST-001,Test Baguette,Test Brand,Food,Bakery,Fresh bread,1,piece,250,250,per piece,vegan,gluten,12,A',
      ].join('\n'),
      'utf8'
    );

    fs.writeFileSync(
      path.join(dataDir, 'flowshopper_users.csv'),
      [
        'user_id,declared_diets,declared_allergens,favorite_categories',
        'V-TEST-001,vegan,gluten,Bakery',
      ].join('\n'),
      'utf8'
    );

    fs.writeFileSync(
      path.join(dataDir, 'flowshopper_orders.csv'),
      [
        'order_id,user_id,order_number,order_date,product_id,quantity',
        'O-TEST-001,V-TEST-001,1,2025-11-01,FS-TEST-001,2',
      ].join('\n'),
      'utf8'
    );

    importAll(db, dataDir);

    const product = db.prepare(
      'SELECT id, name, price, unit_price, stock FROM products'
    ).get();

    expect(product).toEqual({
      id: 'FS-TEST-001',
      name: 'Test Baguette',
      price: 250,
      unit_price: 250,
      stock: 12,
    });

    const villager = db.prepare(
      'SELECT id, declared_diets, declared_allergens, favorite_categories FROM villagers'
    ).get();

    expect(villager).toEqual({
      id: 'V-TEST-001',
      declared_diets: 'vegan',
      declared_allergens: 'gluten',
      favorite_categories: 'Bakery',
    });

    const order = db.prepare(
      'SELECT order_id, user_id, order_number, product_id, quantity FROM orders'
    ).get();

    expect(order).toEqual({
      order_id: 'O-TEST-001',
      user_id: 'V-TEST-001',
      order_number: 1,
      product_id: 'FS-TEST-001',
      quantity: 2,
    });
  });
});

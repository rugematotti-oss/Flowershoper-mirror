// Tests du script d'import : schéma SQLite et chargement des CSV de data/raw

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { openDatabase, createSchema, importAll, ensureDatabase } from '../src/db/import-csv.js';

let tmp;

function writeCsv(name, lines) {
  fs.writeFileSync(path.join(tmp, name), lines.join('\n'));
}

beforeEach(() => {
  tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'fs-import-'));
  writeCsv('flowshopper_catalog.csv', [
    'id,name,brand,category,subcategory,description,size,unit,price_bells,unit_price_bells,unit_price_basis,labels,allergens,stock,nutriscore',
    'FS-0001,Pommes,Verger,Fruits,Pommes,"Croquantes, sucrées",1,kg,250,250,kg,bio,,12,A',
    'FS-0002,"Pain ""maison""",Boulange,Boulangerie,Pain,,400,g,180,450,kg,,gluten,0,B',
  ]);
  writeCsv('flowshopper_users.csv', [
    'user_id,declared_diets,declared_allergens,favorite_categories',
    'V-0001,vegetarien,gluten,Fruits',
  ]);
  writeCsv('flowshopper_orders.csv', [
    'order_id,user_id,order_number,order_date,product_id,quantity',
    'O-1,V-0001,1,2026-11-01,FS-0001,3',
    'O-1,V-0001,1,2026-11-01,FS-0002,1',
  ]);
  vi.spyOn(console, 'log').mockImplementation(() => {});
});

afterEach(() => {
  fs.rmSync(tmp, { recursive: true, force: true });
  vi.restoreAllMocks();
});

describe('import-csv', () => {
  it('crée le dossier de la base et les tables', () => {
    const db = openDatabase(path.join(tmp, 'sub', 'test.sqlite'));
    createSchema(db);
    const tables = db.prepare("SELECT name FROM sqlite_master WHERE type='table'").all().map((t) => t.name);
    expect(tables).toEqual(expect.arrayContaining(['products', 'villagers', 'orders', 'tracked_events', 'confirmed_orders']));
    expect(fs.existsSync(path.join(tmp, 'sub'))).toBe(true);
    db.close();
  });

  it('importe produits, villageois et commandes (guillemets et virgules compris)', () => {
    const db = openDatabase(':memory:');
    createSchema(db);
    importAll(db, tmp);

    const pain = db.prepare('SELECT * FROM products WHERE id = ?').get('FS-0002');
    expect(pain).toMatchObject({ name: 'Pain "maison"', price: 180, stock: 0, allergens: 'gluten' });
    expect(db.prepare('SELECT description FROM products WHERE id = ?').get('FS-0001').description).toBe('Croquantes, sucrées');
    expect(db.prepare('SELECT * FROM villagers').all()).toHaveLength(1);
    expect(db.prepare('SELECT SUM(quantity) AS n FROM orders').get().n).toBe(4);
  });

  it('ignore les fichiers absents', () => {
    const db = openDatabase(':memory:');
    createSchema(db);
    expect(() => importAll(db, path.join(tmp, 'inexistant'))).not.toThrow();
    expect(db.prepare('SELECT COUNT(*) AS n FROM products').get().n).toBe(0);
  });

  it("n'importe qu'une fois quand la base est déjà remplie", () => {
    const file = path.join(tmp, 'db.sqlite');
    ensureDatabase(file, tmp).close();
    fs.rmSync(path.join(tmp, 'flowshopper_catalog.csv'));
    const db = ensureDatabase(file, tmp);
    expect(db.prepare('SELECT COUNT(*) AS n FROM products').get().n).toBe(2);
    db.close();
  });
});

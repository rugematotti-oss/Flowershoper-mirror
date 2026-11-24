// Le script d'import est un squelette : il doit échouer de façon explicite

import { openDatabase, createSchema, importAll } from '../src/db/import-csv.js';

describe('import-csv (squelette)', () => {
  it('signale clairement ce qui reste à implémenter', () => {
    expect(() => openDatabase('x.sqlite')).toThrow(/à implémenter/);
    expect(() => createSchema({})).toThrow(/à implémenter/);
    expect(() => importAll({}, 'data')).toThrow(/à implémenter/);
  });
});

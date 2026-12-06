// Validation des lots d'événements contre contract/events.schema.json (JSON Schema 2020-12)

import fs from 'node:fs';
import path from 'node:path';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';

// Compile le schéma du contrat ; renvoie un validateur de lot et un validateur par événement
export function loadEventValidators(contractDir) {
  const schema = JSON.parse(fs.readFileSync(path.join(contractDir, 'events.schema.json'), 'utf8'));
  const ajv = new Ajv2020({ allErrors: true, strict: false });
  addFormats(ajv);
  ajv.addSchema(schema);
  const event = ajv.getSchema(`${schema.$id}#/$defs/event`);

  // Enveloppe du lot : un objet { events: [...] } de 1 à 50 éléments, sans autre clé
  const envelope = ajv.compile({
    type: 'object',
    required: ['events'],
    additionalProperties: false,
    properties: { events: { ...schema.properties.events, items: {} } },
  });

  const describe = (errors) =>
    (errors ?? []).slice(0, 5).map((e) => `${e.instancePath || '/'} ${e.message}`);

  return {
    // Erreurs de l'enveloppe, ou [] si elle est valide
    checkEnvelope(body) {
      return envelope(body) ? [] : describe(envelope.errors);
    },
    // Erreurs d'un événement, ou [] s'il respecte le contrat
    checkEvent(ev) {
      return event(ev) ? [] : describe(event.errors);
    },
  };
}

#!/usr/bin/env node
// Where each thing in an art batch has got to, worked out from the repository.
//
//   node tools/art-pipeline.mjs sand-pit mine oil-derrick
//   node tools/art-pipeline.mjs barrow-troll ash-drake
//   node tools/art-pipeline.mjs corin-vale
//   node tools/art-pipeline.mjs vehicle:cart          (kind:id when the id alone does not say)
//   node tools/art-pipeline.mjs --json ...
//
// The /art-pipeline skill (.claude/skills/art-pipeline/SKILL.md) starts every run with this,
// the way /mint starts with mint-queue: nothing here is typed, so it cannot be wrong, only
// out of date. A designer's approval of a sheet is read off the sheet's own spec
// ("Status: approved"); an approval of the built models is in the batch log
// (docs/art/batches/<batch>.md) and is the skill's to read, not this tool's.

import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const at = (...p) => join(ROOT, ...p);
const json = (p) => JSON.parse(readFileSync(at(p), 'utf8'));
const has = (p) => existsSync(at(p));

const buildings = json('data/buildings.json');
const buildingList = Array.isArray(buildings) ? buildings : buildings.buildings;
const monsters = json('data/monsters.json').monsters;
const people = json('data/characters.json').characters;
const components = json('data/components.json');
const looks = components.townLife?.traffic?.looks ?? {};
const briefs = readdirSync(at('tools/blender/briefs')).filter((f) => f.endsWith('.md'));

function kindOf(token) {
  const m = /^(building|creature|monster|person|vehicle):(.+)$/.exec(token);
  if (m) return { kind: m[1] === 'monster' ? 'creature' : m[1], id: m[2] };
  if (buildingList.some((b) => b.id === token)) return { kind: 'building', id: token };
  if (monsters.some((x) => x.id === token)) return { kind: 'creature', id: token };
  if (people.some((x) => x.id === token)) return { kind: 'person', id: token };
  if (looks[token] || Object.values(looks).some((l) => l?.hero === token) || has(`tools/blender/vehicles/build_${token.replace(/-/g, '_')}.py`)) {
    return { kind: 'vehicle', id: token };
  }
  return { kind: null, id: token };
}

const approved = (md) => has(md) && /Status:\s*\**\s*approved/i.test(readFileSync(at(md), 'utf8'));
// a brief is named for its batch (vehicle-2-trains), so a vehicle brief counts for an item whose id it names (its spec, docs/art/sheets/{<id>,...}.md)
const briefFor = (id) => briefs.find((f) => f.replace(/\.md$/, '').split(/[-_]/).join('-').includes(id)
  || (f.startsWith('vehicle-') && readFileSync(at(`tools/blender/briefs/${f}`), 'utf8').includes(id)));

function steps({ kind, id }) {
  const u = id.replace(/-/g, '_');
  if (kind === 'building') {
    const b = buildingList.find((x) => x.id === id);
    const sheet = `docs/art/sheets/${id}`;
    // A building that already had its card when its sheet was drawn keeps that card: the
    // card was the sheet's reference (docs/art/LOOK.md). So the card step is only that a
    // card is there, drawn before the sheet or from it.
    const plate = `docs/art/renders/tile-${id}.png`;
    return [
      ['spec + sheet', has(`${sheet}.md`) && has(`${sheet}.png`)],
      ['sheet approved', approved(`${sheet}.md`)],
      ['card', has(plate)],
      ['palette', has(`docs/art/palettes/${id}.json`)],
      ['brief', !!briefFor(id)],
      ['model built', has(`tools/blender/build_${u}.py`) && (has(`docs/world/models/buildings/${b?.hero ?? id}.glb`) || has(`tools/blender/staged/${id}.glb`))],
      ['previews', has(`docs/world/models/buildings/previews/${id}-contact-sheet.png`)],
      ['wired in', !!b?.hero],
    ];
  }
  if (kind === 'creature') {
    const m = monsters.find((x) => x.id === id);
    const sheet = `docs/art/sheets/monster-${id}`;
    return [
      ['spec + sheet', has(`${sheet}.md`) && has(`${sheet}.png`)],
      ['sheet approved', approved(`${sheet}.md`)],
      ['brief', !!briefFor(id)],
      ['model built', (has(`docs/world/models/animals/${id}.glb`) || has(`tools/blender/monsters/staged/${id}.glb`)) && has(`tools/blender/monsters/build_${u}.py`)],
      ['previews', has(`tools/blender/monsters/previews/${id}-contact-sheet.png`)],
      ['wired in', m?.figure?.hero === id],
    ];
  }
  if (kind === 'person') {
    // a person can have more than one sheet (character-athena-mentor, character-athena-herself): the approved one is the one that counts
    const sheets = readdirSync(at('docs/art/sheets')).filter((f) => f === `character-${id}.md` || f.startsWith(`character-${id}-`) && f.endsWith('.md')).map((f) => `docs/art/sheets/${f}`);
    const source = components.personModel.heroes.models[id];
    return [
      ['spec + sheet', sheets.some((f) => has(f.replace(/\.md$/, '.png')))],
      ['sheet approved', sheets.some(approved)],
      ['model built', has(`tools/blender/characters/build_${u}.py`) && (!!source || has(`tools/blender/characters/staged/${id}.glb`))],
      ['wired in', !!source && people.find((x) => x.id === id)?.figure?.model === id],
    ];
  }
  if (kind === 'vehicle') {
    const sheet = `docs/art/sheets/${id}`;
    return [
      ['spec + sheet', has(`${sheet}.md`) && has(`${sheet}.png`)],
      ['sheet approved', approved(`${sheet}.md`)],
      ['palette', has(`docs/art/palettes/${id}.json`)],
      ['brief', !!briefFor(id)],
      ['model built', (has(`docs/world/models/vehicles/${id}.glb`) || has(`tools/blender/vehicles/staged/${id}.glb`)) && has(`tools/blender/vehicles/build_${u}.py`)],
      ['previews', has(`tools/blender/vehicles/previews/${id}-contact-sheet.png`)],
      ['wired in', Object.values(looks).some((l) => l?.hero === id) || !!components.vehicleModel?.heroes?.models?.[id]],
    ];
  }
  return [];
}

const args = process.argv.slice(2);
const asJson = args.includes('--json');
const items = args.filter((a) => a !== '--json').map(kindOf);
if (!items.length) {
  console.error('Usage: node tools/art-pipeline.mjs [--json] <id|kind:id> ...');
  process.exit(2);
}

const report = items.map((it) => {
  const s = steps(it);
  const next = s.find(([, done]) => !done)?.[0] ?? 'done';
  return { ...it, steps: Object.fromEntries(s), next };
});

if (asJson) {
  console.log(JSON.stringify(report, null, 2));
} else {
  for (const r of report) {
    if (!r.kind) { console.log(`${r.id}: not a building, monster, person or vehicle this repository knows (try kind:id)`); continue; }
    console.log(`${r.id} (${r.kind}) - next: ${r.next}`);
    for (const [name, done] of Object.entries(r.steps)) console.log(`  ${done ? '✓' : '○'} ${name}`);
  }
}
process.exit(items.some((i) => !i.kind) ? 1 : 0);

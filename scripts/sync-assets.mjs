// Copies exported art into the game and writes each location's manifest, so manifests can't drift by hand.
// The art lives in its own private repo, a sibling folder (../Undertaken Art); UNDERTAKEN_ART overrides it.
// Without it, the exports already in public/assets are kept and only the manifests are rewritten.
import { copyFileSync, existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const artDir = process.env.UNDERTAKEN_ART ?? join(root, '..', 'Undertaken Art', 'art');
const exportsDir = join(artDir, 'exports');
const haveArt = existsSync(exportsDir);
if (!haveArt) console.log(`No art repo at ${artDir}: keeping the exports already in public/assets.`);
const assetsDir = join(root, 'apps/game/public/assets');
const { version } = JSON.parse(await import('node:fs').then((fs) => fs.readFileSync(join(root, 'apps/game/package.json'), 'utf8')));

const locations = {
  test_street: { models: [], textures: [], audio: ['amb_street'], shared: [] },
  old_quarter: { models: ['env_old_quarter.glb', 'prop_rider.glb', 'prop_carriage.glb', 'prop_runabout.glb', 'prop_hearse.glb', 'prop_mounted.glb'], textures: [], audio: ['amb_street'], shared: ['chr_anselm.glb', 'chr_townsman.glb', 'chr_student.glb', 'chr_townswoman.glb', 'chr_carter.glb', 'chr_constable.glb'] },
  kovar_parlor: { models: ['env_kovar_parlor.glb'], textures: [], audio: ['amb_parlor'], shared: ['chr_anselm.glb', 'chr_tobias.glb', 'chr_hale.glb', 'chr_prosper.glb'] },
  kovar_house: { models: ['env_kovar_house.glb', 'prop_hearse.glb', 'prop_runabout.glb'], textures: [], audio: ['amb_parlor'], shared: ['chr_anselm.glb'] },
  ashcombe: { models: ['env_ashcombe.glb'], textures: [], audio: ['amb_parlor'], shared: ['chr_anselm.glb', 'chr_wren.glb', 'chr_townsman.glb', 'chr_student.glb'] },
  college_hill: { models: ['env_college_hill.glb', 'prop_rider.glb', 'prop_carriage.glb', 'prop_runabout.glb', 'prop_hearse.glb', 'prop_mounted.glb'], textures: [], audio: ['amb_street'], shared: ['chr_anselm.glb', 'chr_townsman.glb', 'chr_student.glb', 'chr_townswoman.glb', 'chr_carter.glb', 'chr_constable.glb'] },
  ashcombe_mansion: { models: ['env_ashcombe_mansion.glb'], textures: [], audio: ['amb_parlor'], shared: ['chr_anselm.glb', 'chr_clara.glb'] },
  merchants_row: { models: ['env_merchants_row.glb', 'prop_rider.glb', 'prop_carriage.glb', 'prop_runabout.glb', 'prop_van.glb', 'prop_hearse.glb', 'prop_mounted.glb'], textures: [], audio: ['amb_street'], shared: ['chr_anselm.glb', 'chr_townsman.glb', 'chr_student.glb', 'chr_townswoman.glb', 'chr_carter.glb', 'chr_constable.glb'] },
  docks: { models: ['env_docks.glb', 'prop_hearse.glb', 'prop_runabout.glb', 'prop_mounted.glb'], textures: [], audio: ['amb_street'], shared: ['chr_anselm.glb', 'chr_rival.glb', 'chr_bruiser.glb', 'prop_weapons.glb', 'chr_constable.glb'] },
  moll_warehouse: { models: ['env_moll_warehouse.glb'], textures: [], audio: ['amb_parlor'], shared: ['chr_anselm.glb', 'chr_moll.glb', 'chr_bruiser.glb'] },
  blackwater_hill: { models: ['env_blackwater_hill.glb', 'prop_rider.glb', 'prop_carriage.glb', 'prop_runabout.glb', 'prop_hearse.glb', 'prop_mounted.glb'], textures: [], audio: ['amb_street'], shared: ['chr_anselm.glb', 'chr_townsman.glb', 'chr_student.glb', 'chr_townswoman.glb', 'chr_carter.glb', 'chr_constable.glb'] },
  ashworth_grounds: { models: ['env_ashworth_grounds.glb', 'prop_hearse.glb', 'prop_runabout.glb', 'prop_mounted.glb'], textures: [], audio: ['amb_churchyard'], shared: ['chr_anselm.glb', 'chr_constable.glb'] },
  st_ambrose: { models: ['env_st_ambrose.glb'], textures: [], audio: ['amb_churchyard'], shared: ['chr_anselm.glb', 'chr_watchman.glb', 'chr_constable.glb', 'chr_rival.glb', 'chr_bruiser.glb', 'prop_grave.glb', 'prop_weapons.glb'] },
};

mkdirSync(join(assetsDir, 'models'), { recursive: true });
mkdirSync(join(assetsDir, 'textures'), { recursive: true });

function publish(file, folder) {
  const target = join(assetsDir, folder, file);
  if (haveArt) {
    const source = join(exportsDir, file);
    if (!existsSync(source)) throw new Error(`Missing export: ${file}`);
    copyFileSync(source, target);
  } else if (!existsSync(target)) throw new Error(`Missing asset: ${file} (no art repo to copy it from)`);
  return statSync(target).size;
}

for (const [location, { models, textures, audio, shared }] of Object.entries(locations)) {
  if (location === 'kovar_parlor' && !existsSync(join(haveArt ? exportsDir : join(assetsDir, 'models'), models[0]))) continue;
  let sizeBytes = 0;
  for (const file of [...models, ...shared]) sizeBytes += publish(file, 'models');
  for (const file of textures) sizeBytes += publish(file, 'textures');
  for (const name of audio) if (!existsSync(join(assetsDir, 'audio', `${name}.ogg`))) throw new Error(`Missing sound: ${name} (run pnpm audio)`);
  const dir = join(assetsDir, 'locations', location);
  mkdirSync(dir, { recursive: true });
  const manifest = { location, version, sizeBytes, assets: { models, textures, audio }, shared };
  writeFileSync(join(dir, 'manifest.json'), `${JSON.stringify(manifest, null, 2)}\n`);
  console.log(`${location}: ${(sizeBytes / 1048576).toFixed(1)} MB`);
}

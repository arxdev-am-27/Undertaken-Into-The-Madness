import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import { Atmosphere } from '../Atmosphere';
import type { LocationManifest } from '../LocationManifest';
import { StreetLife, streetPlan } from '../StreetLife';
import { Station } from '../Station';
import { StreetEdges } from '../StreetEdges';
import { loadBakedLocation } from './Baked';
import { streetHearse, walkSpawn } from './StreetHearse';
import type { LocationContent } from './Location';

const HOURS = {
  morning: { sky: 3.2, gain: 3.2 },
  afternoon: { sky: 3.0, gain: 3.0 },
  evening: { sky: 2.5, gain: 2.5 },
  night: { sky: 2.2, gain: 2.3 },
};

/**
 * Blackwater Hill: the avenue of the rich, above the worst of the fog, under electric light. A road between the Old
 * Quarter and the Docks for anyone; its houses, and the Masque that meets in one of them, are for later.
 */
export async function buildBlackwaterHill(scene: Scene, assets: AssetManager, manifest: LocationManifest, arrivingFrom: string | null, input: InputManager, state: GameState): Promise<LocationContent> {
  const hour = HOURS[state.calendar.phase];
  scene.metadata = { wind: 0.7 };
  const sky = new HemisphericLight('light_sky', new Vector3(0.1, 1, 0.1), scene);
  sky.diffuse = Color3.FromHexString('#b4c0ce');
  sky.groundColor = Color3.FromHexString('#6a6660');
  sky.intensity = hour.sky;
  const { world, point, lamps } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_glow']), HOURS.morning.gain);
  const hearse = await streetHearse(scene, assets, state, 'blackwater_hill', arrivingFrom, point, input, world);
  // A wide avenue: carriages up and down it, a few walkers on the broad pavements.
  const plan = streetPlan(2.6, -56, 56, [[6.0, -56, 56], [-6.0, 56, -56]]);
  const life = await StreetLife.load(scene, assets, state, plan);
  return {
    spawn: hearse?.spawn ?? walkSpawn('blackwater_hill', arrivingFrom, point) ?? { ...point('SPAWN_player'), yaw: Math.PI },
    world,
    systems: [life, new Atmosphere(scene, state, { density: 0.009, lamps, mist: 0.25 }),
      new StreetEdges('blackwater_hill', (edge, now) => (edge.to === 'docks' && now.missions.fresh_material !== 'done' ? { title: 'Harbour Road', line: 'It drops to the quays. You have no business there yet.' } : null), scene),
      // The house where the Masque meets. Its door stays shut to a student of no Standing.
      new Station('masque_door', point('INT_masque'), () => 'Ring at the door', (bus) => bus.emit('banner:show', { title: 'A house on the Hill', line: 'A footman opens the door a hand\'s width, looks at your coat, and shuts it again without a word.' })),
      ...(hearse ? [hearse.drive] : []),
    ],
    ...(hearse ? { drive: hearse.drive } : {}),
    residents: [],
    surface: 'stone',
    ambience: 'amb_street',
  };
}

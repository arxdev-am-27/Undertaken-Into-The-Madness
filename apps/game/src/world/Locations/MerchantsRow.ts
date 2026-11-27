import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import { canSpend } from '../../systems/Days';
import { Atmosphere } from '../Atmosphere';
import type { LocationManifest } from '../LocationManifest';
import { StreetLife } from '../StreetLife';
import { Station } from '../Station';
import { errandStage, redeem } from '../../systems/Errands';
import { loadBakedLocation } from './Baked';
import { StreetEdges } from '../StreetEdges';
import { streetHearse, walkSpawn } from './StreetHearse';
import type { LocationContent } from './Location';

const HOURS = {
  morning: { fog: '#6d757e', sky: 2.9, gain: 3.0 },
  afternoon: { fog: '#5f6771', sky: 2.7, gain: 2.8 },
  evening: { fog: '#464d58', sky: 2.4, gain: 2.3 },
  night: { fog: '#39414c', sky: 2.3, gain: 2.1 },
};

/** Tailor, gunsmith, surgical supply and auction rooms. Shut after the afternoon. */
export async function buildMerchantsRow(scene: Scene, assets: AssetManager, manifest: LocationManifest, arrivingFrom: string | null, input: InputManager, state: GameState): Promise<LocationContent> {
  const hour = HOURS[state.calendar.phase];
  scene.metadata = { wind: 1.1 };
  const sky = new HemisphericLight('light_sky', new Vector3(0.1, 1, 0.1), scene);
  sky.diffuse = Color3.FromHexString('#9fb0c4');
  sky.groundColor = Color3.FromHexString('#6a5f55');
  sky.intensity = hour.sky;
  const { world, point, lamps } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_glow']), HOURS.morning.gain);
  const counter = (id: string, shelf: string, prompt: string) => new Station(id, point(`INT_${shelf}`), (now: GameState) => (canSpend(now, 'shop') ? prompt : null), (bus) => bus.emit('screen:open', { id: 'shop', detail: shelf }));
  // Both vans stand in the road, so the traffic pulls out round them.
  const vans = [point('SPAWN_van_0'), point('SPAWN_van_1')];
  const life = await StreetLife.load(scene, assets, state, {
    lanes: [[
      { x: 2.2, z: -34 }, { x: 2.2, z: -27 }, { x: 0.6, z: -24.5 }, { x: 0.6, z: -15.5 }, { x: 2.2, z: -13 }, { x: 2.2, z: 34 },
      { x: -2.2, z: 34 }, { x: -2.2, z: 10 }, { x: -0.6, z: 7.5 }, { x: -0.6, z: 1 }, { x: -2.2, z: -1.5 }, { x: -2.2, z: -34 }, { x: 2.2, z: -34 },
    ]],
    walks: [[{ x: 4.7, z: -30 }, { x: 4.7, z: 30 }], [{ x: -4.7, z: 30 }, { x: -4.7, z: -30 }]],
    parked: vans.map(({ x, z }) => ({ file: 'prop_van.glb', x, z, heading: Math.PI })),
  });
  const hearse = await streetHearse(scene, assets, state, 'merchants_row', arrivingFrom, point, input, world);
  return {
    spawn: hearse?.spawn ?? walkSpawn('merchants_row', arrivingFrom, point) ?? { ...point('SPAWN_player'), yaw: 0 },
    world,
    systems: [life, new Atmosphere(scene, state, { density: 0.026, lamps, mist: 0.6 }), 
      new StreetEdges('merchants_row', undefined, scene),
      ...(hearse ? [hearse.drive] : []),
      counter('shop_tailor', 'tailor', 'E. Vance, tailoring'),
      counter('shop_gunsmith', 'gunsmith', 'Hobb & Son, gunsmiths'),
      counter('shop_medical', 'medical', 'Pruitt\'s Surgical Supply'),
      counter('shop_auction', 'auction', 'Marsh\'s Auction Rooms'),
      // Edmund Pike's pawned case, behind Marsh's counter.
      new Station('pawn_case', { ...point('INT_auction'), z: point('INT_auction').z - 1.4 }, (now) => (errandStage(now, 'bone_saw') === 'asked' ? 'Redeem Pike\'s ticket at Marsh\'s ($2)' : null), (bus, now) => {
        if (redeem(now, 'bone_saw')) {
          bus.emit('sound', { id: 'paper' });
          bus.emit('banner:show', { title: 'Pike\'s ticket', line: 'A battered mahogany case, brass corners, a surgeon\'s name inside the lid. Two dollars, and the clerk smirks at the name.' });
          bus.emit('campaign:changed', {});
        } else {
          bus.emit('banner:show', { title: 'Marsh\'s', line: '"Two dollars on that ticket, sir. Not a cent less."' });
        }
      }),
    ],
    ...(hearse ? { drive: hearse.drive } : {}),
    residents: [],
    surface: 'stone',
    ambience: 'amb_street',
  };
}

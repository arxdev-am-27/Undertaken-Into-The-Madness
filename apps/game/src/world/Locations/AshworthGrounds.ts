import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import { Atmosphere } from '../Atmosphere';
import type { LocationManifest } from '../LocationManifest';
import { Station } from '../Station';
import { StreetEdges } from '../StreetEdges';
import { loadBakedLocation } from './Baked';
import { streetHearse, walkSpawn } from './StreetHearse';
import type { LocationContent } from './Location';

const SKY = { morning: 2.8, afternoon: 2.6, evening: 2.2, night: 2.0 };

/**
 * Ashworth Grounds: the asylum road, the fence, the gate, and the asylum behind them across rough grass, with the
 * potter's field outside the railings. The gate stays chained until Anselm has business inside (Act II).
 */
export async function buildAshworthGrounds(scene: Scene, assets: AssetManager, manifest: LocationManifest, arrivingFrom: string | null, input: InputManager, state: GameState): Promise<LocationContent> {
  scene.metadata = { wind: 1.4 };
  const sky = new HemisphericLight('light_sky', new Vector3(0.1, 1, 0.1), scene);
  sky.diffuse = Color3.FromHexString('#9aa4ae');
  sky.groundColor = Color3.FromHexString('#5f5a52');
  sky.intensity = SKY[state.calendar.phase];
  const { world, point, lamps } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_glow']), 2.9);
  const hearse = await streetHearse(scene, assets, state, 'ashworth_grounds', arrivingFrom, point, input, world);
  return {
    spawn: hearse?.spawn ?? walkSpawn('ashworth_grounds', arrivingFrom, point) ?? { ...point('SPAWN_player'), yaw: Math.PI },
    world,
    systems: [new Atmosphere(scene, state, { density: 0.028, lamps, mist: 0.7 }),
      new StreetEdges('ashworth_grounds', undefined, scene),
      new Station('asylum_gate', point('INT_gate'), () => 'Try the gate', (bus) => bus.emit('banner:show', { title: 'Ashworth Asylum', line: 'Chained, and a padlock the size of a fist. Somewhere behind the windows, someone is singing.' })),
      ...(hearse ? [hearse.drive] : []),
    ],
    ...(hearse ? { drive: hearse.drive } : {}),
    residents: [],
    surface: 'earth',
    ambience: 'amb_churchyard',
  };
}

import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { PointLight } from '@babylonjs/core/Lights/pointLight';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { InputManager } from '../../input/InputManager';
import type { AssetManager } from '../../core/AssetManager';
import type { LocationManifest } from '../LocationManifest';
import { StreetLife, streetPlan } from '../StreetLife';
import { Atmosphere } from '../Atmosphere';
import { Curios } from '../Curios';
import { Portal } from '../Portal';
import { loadBakedLocation } from './Baked';
import { parkVehicle } from './Parked';
import type { LocationContent } from './Location';

/** Daylight on the people. The hour's look, fog and baked light come from the Atmosphere. */
const SKY_LIGHT = { morning: 2.9, afternoon: 2.7, evening: 2.4, night: 2.3 };
const BAKED_GAIN = 2.9;

export async function buildOldQuarter(scene: Scene, assets: AssetManager, manifest: LocationManifest, arrivingFrom: string | null, _input: InputManager, state: GameState): Promise<LocationContent> {
  scene.metadata = { wind: 1.2 };

  // The street's light is baked. These only touch the characters.
  const sky = new HemisphericLight('light_sky', new Vector3(0.1, 1, 0.1), scene);
  sky.diffuse = Color3.FromHexString('#9fb0c4');
  sky.groundColor = Color3.FromHexString('#6a5f55');
  sky.intensity = SKY_LIGHT[state.calendar.phase];
  const lantern = new PointLight('light_door', new Vector3(-4.6, 2.8, -1.5), scene);
  lantern.diffuse = Color3.FromHexString('#D9A441');
  lantern.intensity = 2.2;
  lantern.range = 11;

  const { world, point, lamps } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_glow', 'mat_sign_kovar', 'mat_sign_doors', 'mat_sign_stop', 'mat_sign_tram']), BAKED_GAIN);
  const door = point('INT_parlor_door');
  const garage = point('INT_garage_door');
  const gate = { x: 0, y: 0, z: -36.6 };
  const stop = point('INT_streetcar');
  const row = point('INT_row');
  const spawn =
    arrivingFrom === 'kovar_parlor' ? { x: door.x + 1.5, y: 0.15, z: door.z, yaw: Math.PI / 2 }
    : arrivingFrom === 'garage' || arrivingFrom === 'kovar_house' ? { x: garage.x + 1.8, y: 0.15, z: garage.z, yaw: Math.PI / 2 }
    : arrivingFrom === 'st_ambrose' ? { x: gate.x, y: 0, z: gate.z + 1, yaw: 0 }
    : arrivingFrom === 'college_hill' ? { x: stop.x + 0.4, y: 0.15, z: stop.z - 1.6, yaw: Math.PI }
    : arrivingFrom === 'merchants_row' ? { x: row.x, y: 0, z: row.z - 1.4, yaw: Math.PI }
    : arrivingFrom === 'docks' ? { x: 4.4, y: 0.15, z: 11.2, yaw: -Math.PI / 2 }
    : { ...point('SPAWN_player'), yaw: Math.PI };
  // The hearse waits in the open garage while it's home.
  if (state.hearse.at === 'home') await parkVehicle(scene, assets, state, point('SPAWN_parked'), -Math.PI / 2);
  const life = await StreetLife.load(scene, assets, state, streetPlan(2.2, -34, 24, [[4.7, -30, 25], [-4.7, 30, -30]]));
  return {
    spawn,
    world,
    systems: [life, new Atmosphere(scene, state, { density: 0.03, lamps, mist: 0.75 }), new Portal('door_kovar', door, 'Enter Kovar & Sons', 'kovar_parlor'), new Portal('door_garage', garage, 'Into the garage', 'kovar_house', undefined, 'garage'), new Portal('gate_ambrose', gate, 'Enter St. Ambrose', 'st_ambrose', () => {
        if (!state.flags.includes('wren_offer')) return { title: 'St. Ambrose', line: 'Your uncle\'s customers end up in there. You have no reason to go in.' };
        return state.calendar.phase === 'night' ? null : { title: 'Not by daylight', line: 'The sexton is about, and half the street can see this gate. It will keep until dark.' };
      }),
      new Portal('cab_hill', stop, 'Ride the streetcar to College Hill', 'college_hill'),
      new Portal('walk_row', row, 'Walk over to Merchants Row', 'merchants_row'),
      new Portal('walk_docks', { x: 5.4, y: 0.15, z: 11.2 }, 'Down the alley to the Docks', 'docks', () => (state.missions.fresh_material === 'done' ? null : { title: 'The alley', line: 'It runs down to the quays. You have no business there yet.' })),
      new Curios('old_quarter'),
    ],
    residents: [],
    surface: 'stone',
    ambience: 'amb_street',
  };
}

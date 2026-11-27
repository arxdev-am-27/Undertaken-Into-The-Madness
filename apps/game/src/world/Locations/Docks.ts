import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import type { EventBus } from '../../core/EventBus';
import type { GameSystem } from '../../core/GameSystem';
import { Atmosphere } from '../Atmosphere';
import type { LocationManifest } from '../LocationManifest';
import { Lantern } from '../Lantern';
import { Portal } from '../Portal';
import { Station } from '../Station';
import { loadBakedLocation } from './Baked';
import { StreetEdges } from '../StreetEdges';
import { streetHearse, walkSpawn } from './StreetHearse';
import type { LocationContent } from './Location';

const HOURS = {
  morning: { sea: '#7a858f', coal: '#6c6456', sky: 2.7, gain: 2.9 },
  afternoon: { sea: '#6c7782', coal: '#5f584c', sky: 2.5, gain: 2.7 },
  evening: { sea: '#4a5560', coal: '#443f37', sky: 2.2, gain: 2.3 },
  night: { sea: '#333c47', coal: '#2e2a25', sky: 2.1, gain: 2.1 },
};

/** Sea fog on the piers, brown coal smog on the warehouse side. x is the quay's edge to the warehouse fronts. */
const SEA_X = -11;
const COAL_X = 8;

class Air implements GameSystem {
  private unsubscribe: (() => void) | null = null;

  constructor(private readonly scene: Scene, private readonly sea: Color3, private readonly coal: Color3) {}

  init(_state: GameState, bus: EventBus): void {
    this.unsubscribe = bus.on('player:moved', ({ position: { x } }) => {
      const share = Math.min(1, Math.max(0, (x - SEA_X) / (COAL_X - SEA_X)));
      this.scene.fogColor = Color3.Lerp(this.sea, this.coal, share);
      this.scene.clearColor = this.scene.fogColor.toColor4();
      this.scene.fogDensity = 0.02 + share * 0.012;
    });
  }

  update(): void {}

  dispose(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
  }
}

/** The quay. Quiet by day. If Anselm defied Moll, her crew own it after dark. */
export async function buildDocks(scene: Scene, assets: AssetManager, manifest: LocationManifest, arrivingFrom: string | null, input: InputManager, state: GameState): Promise<LocationContent> {
  const hour = HOURS[state.calendar.phase];
  const sea = Color3.FromHexString(hour.sea);
  const coal = Color3.FromHexString(hour.coal);
  scene.fogColor = sea;
  scene.metadata = { wind: 1.7 };
  const sky = new HemisphericLight('light_sky', new Vector3(0.1, 1, 0.1), scene);
  sky.diffuse = Color3.FromHexString('#9fb0c4');
  sky.groundColor = Color3.FromHexString('#5f564c');
  sky.intensity = hour.sky;
  const { world, point, lamps } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_glow']), HOURS.morning.gain);
  const night = state.calendar.phase === 'night';
  const hostile = night && state.flags.includes('moll_defied');
  const lantern = new Lantern(scene);
  const hearse = await streetHearse(scene, assets, state, 'docks', arrivingFrom, point, input, world);
  const home = arrivingFrom === 'moll_warehouse' ? { ...point('SPAWN_from_moll'), yaw: -Math.PI / 2 } : null;
  return {
    spawn: hearse?.spawn ?? home ?? walkSpawn('docks', arrivingFrom, point) ?? { ...point('SPAWN_player'), yaw: Math.PI },
    world,
    systems: [new Atmosphere(scene, state, { density: 0.03, lamps, mist: 0.5, ownFogColour: true }), 
      lantern,
      new Air(scene, sea, coal),
      new Portal('door_moll', point('INT_moll'), 'The door with the chalk mark', 'moll_warehouse', () => {
        if (night) return { title: 'Barred', line: 'Whatever is done in there after dark, it is done with the door barred.' };
        return state.flags.includes('moll_defied') ? { title: 'Barred', line: '"She\'s not at home to you," says a voice through the planks.' } : null;
      }),
      new StreetEdges('docks', undefined, scene),
      ...(hearse ? [hearse.drive] : []),
      new Station('berth', point('INT_berth'), () => 'Read the ship\'s name', (bus) => bus.emit('banner:show', { title: 'S.S. MARGARITA', line: 'Bound for Lisbon and the Adriatic, says the agent\'s board. You stood on a quay like this one in Vesz, seeing someone off.' })),
    ],
    ...(hearse ? { drive: hearse.drive } : {}),
    followPlayer: (player) => lantern.follow(player),
    surface: 'stone',
    ambience: 'amb_street',
    armed: true,
    enemies: hostile ? [{ id: 'rival', kind: 'rival', ...point('SPAWN_rival') }, { id: 'bruiser', kind: 'bruiser', ...point('SPAWN_bruiser') }] : [],
    fog: 1.2,
  };
}

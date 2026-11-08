import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import type { AssetManager } from '../../core/AssetManager';
import type { InputManager } from '../../input/InputManager';
import { canSpend } from '../../systems/Days';
import { payCall } from '../../systems/Society';
import type { LocationManifest } from '../LocationManifest';
import { Portal } from '../Portal';
import { Station } from '../Station';
import { WindowView } from '../WindowView';
import { loadBakedLocation } from './Baked';
import type { LocationContent } from './Location';

/** The drawing room. Calls are paid here, one to a phase, and the ballroom waits through the arch. */
export async function buildAshcombeMansion(scene: Scene, assets: AssetManager, manifest: LocationManifest, _arrivingFrom: string | null, _input: InputManager, _state: GameState): Promise<LocationContent> {
  scene.clearColor = Color3.Black().toColor4();
  const room = new HemisphericLight('light_room', new Vector3(0, 1, 0), scene);
  room.diffuse = Color3.FromHexString('#cfc6b6');
  room.groundColor = Color3.FromHexString('#6a5f52');
  room.intensity = 5;
  const { world, point } = await loadBakedLocation(scene, assets, manifest.assets.models[0]!, new Set(['mat_view', 'mat_glow']), 3.8);
  const clara = point('SPAWN_clara');
  return {
    spawn: { ...point('SPAWN_player'), yaw: 0 },
    world,
    systems: [new WindowView(scene), 
      new Portal('mansion_out', point('INT_exit'), 'Take your leave', 'college_hill'),
      new Station('talk_clara', point('INT_clara'), (now: GameState) => (canSpend(now, 'call') ? 'Sit with Miss Ashcombe' : null), (bus, now) => bus.emit('dialogue:play', { id: payCall(now), then: 'call' })),
    ],
    residents: [{ id: 'clara', x: clara.x, y: clara.y, z: clara.z, heading: Math.PI, clip: 'idle' }],
    surface: 'wood',
    fill: true,
    ambience: 'amb_parlor',
  };
}
